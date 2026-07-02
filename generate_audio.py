"""PEMA Audio Generation Module - edge-tts based TTS for 21-day textbook"""
import asyncio
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import edge_tts
import sys
sys.path.insert(0, str(Path(__file__).parent / "src"))
from student_config import get_student_paths

# Voice Config
VOICE_FEMALE = "en-US-JennyNeural"
VOICE_MALE = "en-US-GuyNeural"
VOICE_RATE = "-5%"

# Module mapping (with module numbers matching textbook structure)
AUDIO_MODULES = {
    "reading":    {"field": "reading_material",    "voice": VOICE_FEMALE, "num": 6, "label": "Reading Material"},
    "listening":  {"field": "listening_material",  "voice": VOICE_FEMALE, "num": 7, "label": "Listening Material"},
    "roleplay":   {"field": "roleplay_scenario",   "voice": VOICE_FEMALE, "num": 8, "label": "Roleplay"},
    "speech":     {"field": "speech_framework",    "voice": VOICE_MALE,   "num": 9, "label": "Speech Framework"},
}


class AudioGenerator:
    def __init__(self, project_root=None, student=None):
        self.project_root = Path(project_root or Path(__file__).parent)
        self.student = student
        if student:
            self.cache_dir = self.project_root / ".cache" / student
            self.audio_dir = self.project_root / "output" / student / "audio"
        else:
            self.cache_dir = self.project_root / ".cache"
            self.audio_dir = self.project_root / "output" / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self._retry_count = 2
        self._retry_delay = 1.0

    def _audio_filename(self, day, mod_key):
        """Generate audio filename with module number: day{N}_m{M}_{label}.mp3"""
        mod = AUDIO_MODULES[mod_key]
        return f"day{day}_m{mod['num']}_{mod['label'].lower().replace(' ', '_')}.mp3"

    # Content Extraction Layer

    def extract_english(self, text):
        """Extract English-only content from mixed Chinese/English text."""
        if not text:
            return ""
        lines = text.split("\n")
        english_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            cleaned = re.sub(r"^[•‣⁃⁄∙\-\*]\s*", "", line)
            cleaned = re.sub(r"^\d+[\.\)]\s*", "", cleaned)
            has_english = bool(re.search(r"[a-zA-Z]{2,}", cleaned))
            has_chinese = bool(re.search(r"[一-鿿]", cleaned))
            if has_english:
                if has_chinese:
                    eng_parts = re.findall(r"[a-zA-Z][a-zA-Z\s',.\-!?;:\"'()]+", cleaned)
                    if eng_parts:
                        combined = " ".join(p.strip() for p in eng_parts if len(p.strip()) > 1)
                        if combined:
                            english_lines.append(combined)
                else:
                    english_lines.append(cleaned)
        return "\n".join(english_lines)

    def parse_dialogue(self, text):
        """Parse dialogue format into speaker segments."""
        if not text:
            return []
        lines = text.split("\n")
        segments = []
        current_speaker = None
        current_text = []
        for line in lines:
            line = line.strip()
            if not line:
                if current_speaker and current_text:
                    segments.append({"speaker": current_speaker, "text": " ".join(current_text)})
                    current_text = []
                continue
            m = re.match(r"^([A-Z])[\.\):\s]+(.+)", line)
            if not m:
                m = re.match(r"^\(([A-Z])\)[\s:]+(.+)", line)
            if not m:
                m = re.match(r"^([A-Z][a-z]+(?:\s[A-Z][a-z]+)*):[\s]+(.+)", line)
            if m:
                if current_speaker and current_text:
                    segments.append({"speaker": current_speaker, "text": " ".join(current_text)})
                    current_text = []
                current_speaker = m.group(1)
                current_text.append(m.group(2).strip())
            else:
                if current_speaker:
                    current_text.append(line)
                else:
                    current_speaker = "A"
                    current_text.append(line)
        if current_speaker and current_text:
            segments.append({"speaker": current_speaker, "text": " ".join(current_text)})
        return segments

    def _load_day_cache(self, day):
        cache_path = self.cache_dir / f"day_{day}_parsed.json"
        if not cache_path.exists():
            return None
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[WARN] Failed to load cache for day {day}: {e}")
            return None

    # Audio Generation Layer

    async def _generate_audio_chunk(self, text, voice, output_path):
        """Generate a single TTS audio chunk using edge-tts."""
        for attempt in range(self._retry_count + 1):
            try:
                communicate = edge_tts.Communicate(text, voice, rate=VOICE_RATE)
                await communicate.save(str(output_path))
                return True
            except Exception as e:
                if attempt < self._retry_count:
                    print(f"  [RETRY] TTS attempt {attempt+1} failed: {e}, retrying...")
                    await asyncio.sleep(self._retry_delay)
                else:
                    print(f"  [ERROR] TTS failed after {self._retry_count+1} attempts: {e}")
                    return False

    def _merge_audio_files(self, audio_files, output_path):
        """Merge multiple audio files into one.
        Tries pydub first; falls back to binary concatenation for MP3 files.
        """
        # Try pydub first (needs ffmpeg)
        try:
            from pydub import AudioSegment
            combined = AudioSegment.empty()
            silence = AudioSegment.silent(duration=300)
            for i, f in enumerate(audio_files):
                segment = AudioSegment.from_file(str(f))
                combined += segment
                if i < len(audio_files) - 1:
                    combined += silence
            combined.export(str(output_path), format="mp3", bitrate="128k")
            return True
        except Exception:
            pass

        # Fallback: binary concatenation for MP3 files
        try:
            with open(output_path, "wb") as out_f:
                for i, f in enumerate(audio_files):
                    with open(f, "rb") as in_f:
                        out_f.write(in_f.read())
            return True
        except Exception as e:
            print(f"  [ERROR] Merge failed: {e}")
            return False

    def _get_audio_duration(self, path):
        """Get audio duration in seconds.
        Uses pydub/ffmpeg if available, otherwise estimates from file size.
        MP3 at 128kbps ≈ 16KB/sec
        """
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(str(path))
            return len(audio) / 1000.0
        except Exception:
            # Estimate from file size: 128kbps = 16KB/sec
            size = Path(path).stat().st_size
            return size / 16000.0

    # Module Processing Layer

    async def generate_reading(self, day, data, day_dir):
        """Generate reading audio (Module 6)."""
        text = data.get("reading_material", "")
        english = self.extract_english(text)
        if not english.strip():
            print(f"  [SKIP] Day {day} reading: no English content")
            return {"valid": False, "error": "empty"}
        output_path = day_dir / self._audio_filename(day, "reading")
        if output_path.exists() and output_path.stat().st_size > 10240:
            print(f"  [SKIP] Day {day} reading: already exists")
            return {"valid": True, "path": str(output_path)}
        ok = await self._generate_audio_chunk(english, VOICE_FEMALE, output_path)
        if not ok:
            return {"valid": False, "error": "tts_failed"}
        return self._verify_result(output_path, "reading")

    async def generate_listening(self, day, data, day_dir):
        """Generate listening audio (Module 7) - dialogue with speaker alternation."""
        text = data.get("listening_material", "")
        segments = self.parse_dialogue(text)
        if not segments:
            english = self.extract_english(text)
            if not english.strip():
                print(f"  [SKIP] Day {day} listening: no content")
                return {"valid": False, "error": "empty"}
            output_path = day_dir / self._audio_filename(day, "listening")
            ok = await self._generate_audio_chunk(english, VOICE_FEMALE, output_path)
            if not ok:
                return {"valid": False, "error": "tts_failed"}
            return self._verify_result(output_path, "listening")
        output_path = day_dir / self._audio_filename(day, "listening")
        if output_path.exists() and output_path.stat().st_size > 10240:
            print(f"  [SKIP] Day {day} listening: already exists")
            return {"valid": True, "path": str(output_path), "segments": len(segments)}
        tmp_files = []
        for i, seg in enumerate(segments):
            eng = self.extract_english(seg["text"])
            if not eng.strip():
                continue
            tmp_path = day_dir / f"_tmp_listening_{i}.mp3"
            ok = await self._generate_audio_chunk(eng, VOICE_FEMALE, tmp_path)
            if ok:
                tmp_files.append(tmp_path)
        if not tmp_files:
            return {"valid": False, "error": "no_segments"}
        ok = self._merge_audio_files(tmp_files, output_path)
        for f in tmp_files:
            f.unlink(missing_ok=True)
        if not ok:
            return {"valid": False, "error": "merge_failed"}
        result = self._verify_result(output_path, "listening")
        result["segments"] = len(segments)
        return result

    async def generate_roleplay(self, day, data, day_dir):
        """Generate roleplay audio (Module 8)."""
        text = data.get("roleplay_scenario", "")
        english = self.extract_english(text)
        if not english.strip():
            print(f"  [SKIP] Day {day} roleplay: no English content")
            return {"valid": False, "error": "empty"}
        output_path = day_dir / self._audio_filename(day, "roleplay")
        if output_path.exists() and output_path.stat().st_size > 10240:
            print(f"  [SKIP] Day {day} roleplay: already exists")
            return {"valid": True, "path": str(output_path)}
        ok = await self._generate_audio_chunk(english, VOICE_FEMALE, output_path)
        if not ok:
            return {"valid": False, "error": "tts_failed"}
        return self._verify_result(output_path, "roleplay")

    async def generate_speech(self, day, data, day_dir):
        """Generate speech audio (Module 9) - male voice."""
        text = data.get("speech_framework", "")
        english = self.extract_english(text)
        if not english.strip():
            print(f"  [SKIP] Day {day} speech: no English content")
            return {"valid": False, "error": "empty"}
        output_path = day_dir / self._audio_filename(day, "speech")
        if output_path.exists() and output_path.stat().st_size > 10240:
            print(f"  [SKIP] Day {day} speech: already exists")
            return {"valid": True, "path": str(output_path)}
        ok = await self._generate_audio_chunk(english, VOICE_MALE, output_path)
        if not ok:
            return {"valid": False, "error": "tts_failed"}
        return self._verify_result(output_path, "speech")

    # Verification Layer

    def verify_audio_file(self, path):
        """Verify a single audio file."""
        path = Path(path)
        if not path.exists():
            return {"valid": False, "error": "file_not_found"}
        size = path.stat().st_size
        if size < 10240:
            return {"valid": False, "error": "file_too_small", "size": size}
        try:
            with open(path, "rb") as f:
                header = f.read(10)
            is_mp3 = (
                header[:3] == b"ID3" or
                (header[0] == 0xff and (header[1] & 0xe0) == 0xe0) or
                header[:4] == b"OggS"
            )
            if not is_mp3:
                return {"valid": False, "error": "invalid_format", "size": size}
        except Exception:
            return {"valid": False, "error": "read_error", "size": size}
        duration = self._get_audio_duration(path)
        if duration < 1.0:
            return {"valid": False, "error": "too_short", "duration": duration, "size": size}
        return {"valid": True, "duration": round(duration, 1), "size": size}

    def verify_day_audio(self, day):
        """Verify all audio files for a given day."""
        day_dir = self.audio_dir / f"day{day}"
        result = {"day": day, "modules": {}, "all_valid": True}
        for mod_key in AUDIO_MODULES:
            fpath = day_dir / self._audio_filename(day, mod_key)
            mod_result = self.verify_audio_file(fpath)
            result["modules"][mod_key] = mod_result
            if not mod_result.get("valid"):
                result["all_valid"] = False
        return result

    def _verify_result(self, path, module_name):
        v = self.verify_audio_file(path)
        v["path"] = str(path)
        return v

    # Batch Interface

    async def generate_day_audio(self, day, modules=None, force=False):
        """Generate audio for a single day."""
        data = self._load_day_cache(day)
        if not data:
            print(f"[SKIP] Day {day}: no cache found")
            return {"day": day, "error": "no_cache", "modules": {}}
        day_dir = self.audio_dir / f"day{day}"
        day_dir.mkdir(parents=True, exist_ok=True)
        mods = modules or list(AUDIO_MODULES.keys())
        results = {}
        for mod_key in mods:
            if mod_key not in AUDIO_MODULES:
                print(f"[WARN] Unknown module: {mod_key}")
                continue
            mod_info = AUDIO_MODULES[mod_key]
            label = mod_info["label"]
            print(f"  [{label}] Generating day {day}...")
            fpath = day_dir / self._audio_filename(day, mod_key)
            if not force and fpath.exists() and fpath.stat().st_size > 10240:
                print(f"  [{label}] Already exists, skipping")
                v = self.verify_audio_file(fpath)
                v["path"] = str(fpath)
                results[mod_key] = v
                continue
            if force and fpath.exists():
                fpath.unlink()
            gen_func = getattr(self, f"generate_{mod_key}")
            result = await gen_func(day, data, day_dir)
            results[mod_key] = result
        manifest = self._build_manifest(day, results)
        manifest_path = day_dir / f"day{day}_audio_manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Manifest written: {manifest_path}")
        return manifest
    async def generate_batch(self, start=1, end=21, modules=None, force=False):
        """Generate audio for multiple days."""
        results = {}
        total = end - start + 1
        success = 0
        failed = 0
        start_time = time.time()
        for day in range(start, end + 1):
            print(f"\n{'='*40}")
            print(f"Day {day}/{end} ({day-start+1}/{total})")
            print(f"{'='*40}")
            try:
                result = await self.generate_day_audio(day, modules, force)
                results[day] = result
                if result.get("all_valid", False):
                    success += 1
                else:
                    failed += 1
            except Exception as e:
                print(f"[ERROR] Day {day}: {e}")
                results[day] = {"day": day, "error": str(e), "all_valid": False}
                failed += 1
        elapsed = time.time() - start_time
        summary = {
            "start": start, "end": end,
            "success": success, "failed": failed,
            "elapsed_sec": round(elapsed, 1),
            "results": results,
        }
        print(f"\n{'='*40}")
        print(f"BATCH COMPLETE: {success}/{total} success, {elapsed:.1f}s")
        print(f"{'='*40}")
        return summary

    def _build_manifest(self, day, results):
        manifest = {
            "day": day,
            "generated_at": datetime.now().isoformat(),
            "voice_config": {
                "female": VOICE_FEMALE,
                "male": VOICE_MALE,
                "rate": VOICE_RATE,
            },
            "modules": {},
            "all_valid": True,
        }
        for mod_key, r in results.items():
            mod_info = {
                "valid": r.get("valid", False),
                "path": r.get("path", ""),
            }
            if r.get("duration"):
                mod_info["duration_sec"] = r["duration"]
            if r.get("size"):
                mod_info["size_kb"] = round(r["size"] / 1024, 1)
            if r.get("segments"):
                mod_info["segments"] = r["segments"]
            if r.get("error"):
                mod_info["error"] = r["error"]
            manifest["modules"][mod_key] = mod_info
            if not mod_info["valid"]:
                manifest["all_valid"] = False
        return manifest


# CLI Interface

def main():
    import argparse
    parser = argparse.ArgumentParser(description="PEMA Audio Generator (edge-tts)")
    parser.add_argument("--student", "-S", type=str, default=None,
                        help="学员名称（zhf/akang/...），自动拼接缓存和音频路径")
    parser.add_argument("--day", "-d", type=int, help="Generate audio for a specific day")
    parser.add_argument("--start", "-s", type=int, default=1, help="Start day (default: 1)")
    parser.add_argument("--end", "-e", type=int, default=21, help="End day (default: 21)")
    parser.add_argument("--module", "-m", nargs="+", choices=list(AUDIO_MODULES.keys()),
                        help="Specific modules to generate")
    parser.add_argument("--force", "-f", action="store_true", help="Force regenerate")
    parser.add_argument("--verify", action="store_true", help="Verify audio for --day")
    parser.add_argument("--verify-all", action="store_true", help="Verify all days")
    parser.add_argument("--json-log", action="store_true", help="Output JSON progress messages")
    args = parser.parse_args()
    gen = AudioGenerator(student=args.student)
    if args.json_log:
        import builtins
        _orig_print = builtins.print
        def _json_print(*a, **kw):
            msg = " ".join(str(x) for x in a)
            _orig_print(json.dumps({"type": "log", "msg": msg}), flush=True)
        builtins.print = _json_print
    if args.verify:
        if args.day:
            r = gen.verify_day_audio(args.day)
            print(json.dumps(r, indent=2))
        else:
            print("ERROR: --verify requires --day")
            sys.exit(1)
    elif args.verify_all:
        for d in range(args.start, args.end + 1):
            r = gen.verify_day_audio(d)
            status = "OK" if r["all_valid"] else "FAIL"
            mods = ", ".join(f"{k}:{'OK' if v.get('valid') else 'FAIL'}"
                           for k, v in r["modules"].items())
            print(f"Day {d:2d}: {status} [{mods}]")
    elif args.day:
        result = asyncio.run(gen.generate_day_audio(args.day, args.module, args.force))
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        result = asyncio.run(gen.generate_batch(args.start, args.end, args.module, args.force))
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()