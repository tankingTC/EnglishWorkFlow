#!/usr/bin/env python
"""PEMA Audio Upload to Aliyun OSS + QR Code Generation"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

sys.path.insert(0, str(Path(__file__).parent / "src"))
from student_config import get_student_paths

AUDIO_MODULES = {
    "reading":    {"num": 6, "label": "阅读材料", "en": "Reading Material"},
    "listening":  {"num": 7, "label": "听力材料", "en": "Listening Material"},
    "roleplay":   {"num": 8, "label": "角色扮演", "en": "Roleplay"},
    "speech":     {"num": 9, "label": "演讲框架", "en": "Speech Framework"},
}


class AudioUploader:
    def __init__(self, storage=None, student=None):
        self.project_root = Path(__file__).parent
        self.student = student
        if student:
            self.audio_dir = self.project_root / "output" / student / "audio"
            self.cache_dir = self.project_root / ".cache" / student
            self.qrcode_dir = self.project_root / "output" / student / "qrcode"
        else:
            self.audio_dir = self.project_root / "output" / "audio"
            self.cache_dir = self.project_root / ".cache"
            self.qrcode_dir = self.project_root / "output" / "qrcode"
        self.qrcode_dir.mkdir(parents=True, exist_ok=True)
        self._storage = storage

    @property
    def storage(self):
        if self._storage is None:
            from src.cloud_storage import create_storage
            self._storage = create_storage()
        return self._storage

    def _audio_filename(self, day, mod_key):
        mod = AUDIO_MODULES[mod_key]
        num = mod["num"]
        en = mod["en"].lower().replace(" ", "_")
        return f"day{day}_m{num}_{en}.mp3"

    def upload_day_audio(self, day_num):
        day_dir = self.audio_dir / f"day{day_num}"
        urls = {}
        for mod_key in AUDIO_MODULES:
            filename = self._audio_filename(day_num, mod_key)
            local_path = day_dir / filename
            if not local_path.exists():
                print(f"  [SKIP] {filename} not found")
                continue
            # 学员专属 OSS 路径
            if self.student:
                remote_key = f"audio/{self.student}/day{day_num}/{filename}"
            else:
                remote_key = f"audio/day{day_num}/{filename}"
            url = self.storage.upload_file(str(local_path), remote_key)
            urls[mod_key] = url
            print(f"  Uploaded: {filename}")
        return urls

    def upload_all_audio(self, start=1, end=21):
        all_urls = {}
        for day in range(start, end + 1):
            print(f"Day {day}/{end}...")
            urls = self.upload_day_audio(day)
            all_urls[day] = urls
        return all_urls
    def generate_index_page(self, audio_urls):
        days_info = []
        for day in sorted(audio_urls.keys()):
            title = f"Day {day}"
            cache_path = self.cache_dir / f"day_{day}_parsed.json"
            if cache_path.exists():
                try:
                    data = json.loads(cache_path.read_text(encoding="utf-8"))
                    t = data.get("title", "")
                    if t:
                        m = re.match(r"^(Day \d+:?\s*[^\(（]+)", t)
                        title = m.group(1).strip() if m else t.split("(")[0].split("（")[0].strip()
                except Exception:
                    pass
            modules = []
            for mod_key, info in AUDIO_MODULES.items():
                url = audio_urls[day].get(mod_key, "")
                modules.append({"label": info["label"], "url": url, "duration": ""})
            days_info.append({"day": day, "title": title, "modules": modules})
        template_path = self.project_root / "templates" / "audio_index.html"
        html = template_path.read_text(encoding="utf-8")
        html = html.replace("__AUDIO_DATA__", json.dumps(days_info, ensure_ascii=False))
        # 学员专属播放页目录
        if self.student:
            out_dir = self.project_root / "output" / self.student / "player"
        else:
            out_dir = self.project_root / "output" / "player"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "index.html"
        out_path.write_text(html, encoding="utf-8")
        print(f"Index page generated: {out_path}")
        return out_path

    def upload_index_page(self, local_path=None):
        if local_path is None:
            if self.student:
                local_path = self.project_root / "output" / self.student / "player" / "index.html"
            else:
                local_path = self.project_root / "output" / "player" / "index.html"
        # 学员专属 OSS 路径
        if self.student:
            remote_key = f"audio/{self.student}/index.html"
        else:
            remote_key = "index.html"
        url = self.storage.upload_file(str(local_path), remote_key)
        print(f"Index page uploaded: {url}")
        return url

    def generate_qrcode(self, url, output_path=None):
        if output_path is None:
            output_path = self.qrcode_dir / "textbook_audio.png"
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=1)
        qr.add_data(url)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        qr_img = qr_img.resize((160, 160), Image.LANCZOS)
        final = Image.new("RGB", (160, 160), "white")
        final.paste(qr_img, (0, 0))
        final.save(str(output_path), "PNG")
        print(f"QR code generated: {output_path}")
        return output_path
    def run(self, start=1, end=21, upload=True, qrcode=True):
        result = {}
        index_url = None
        if upload:
            print("=== Uploading audio files ===")
            all_urls = self.upload_all_audio(start, end)
            result["audio_urls"] = all_urls
            print("=== Generating index page ===")
            index_path = self.generate_index_page(all_urls)
            result["index_path"] = str(index_path)
            print("=== Uploading index page ===")
            index_url = self.upload_index_page(index_path)
            result["index_url"] = index_url
        else:
            domain = os.getenv("ALIYUN_OSS_DOMAIN", "http://jkenglish.top")
            if self.student:
                index_url = f"{domain}/audio/{self.student}/index.html"
            else:
                index_url = f"{domain}/index.html"
        if qrcode and index_url:
            print("=== Generating QR code ===")
            qr_path = self.generate_qrcode(index_url)
            result["qrcode_path"] = str(qr_path)
            result["qrcode_url"] = index_url
        return result


def main():
    parser = argparse.ArgumentParser(description="PEMA Audio Uploader")
    parser.add_argument("--student", "-S", type=str, default=None,
                        help="学员名称（zhf/akang/...），自动拼接路径")
    parser.add_argument("--day", "-d", type=int, help="Upload single day")
    parser.add_argument("--start", "-s", type=int, default=1)
    parser.add_argument("--end", "-e", type=int, default=21)
    parser.add_argument("--upload-only", action="store_true")
    parser.add_argument("--qrcode-only", action="store_true")
    parser.add_argument("--reindex", action="store_true", help="Regenerate and re-upload index page only")
    args = parser.parse_args()
    uploader = AudioUploader(student=args.student)
    if args.qrcode_only:
        domain = os.getenv("ALIYUN_OSS_DOMAIN", "http://jkenglish.top")
        if args.student:
            url = f"{domain}/audio/{args.student}/index.html"
        else:
            url = f"{domain}/index.html"
        uploader.generate_qrcode(url)
    elif args.reindex:
        # Regenerate index page with correct Content-Type
        print("=== Building audio URL map from OSS ===")
        all_urls = {}
        for day in range(args.start, args.end + 1):
            day_urls = {}
            for mod_key in AUDIO_MODULES:
                filename = uploader._audio_filename(day, mod_key)
                if args.student:
                    day_urls[mod_key] = f"{uploader.storage.domain}/audio/{args.student}/day{day}/{filename}"
                else:
                    day_urls[mod_key] = f"{uploader.storage.domain}/audio/day{day}/{filename}"
            all_urls[day] = day_urls
        print("=== Generating index page ===")
        index_path = uploader.generate_index_page(all_urls)
        print("=== Uploading index page ===")
        url = uploader.upload_index_page(index_path)
        print(f"Done: {url}")
    elif args.day:
        urls = uploader.upload_day_audio(args.day)
        print(json.dumps(urls, indent=2))
    elif args.upload_only:
        result = uploader.run(start=args.start, end=args.end, upload=True, qrcode=False)
        print(json.dumps(result, indent=2))
    else:
        result = uploader.run(start=args.start, end=args.end)
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()