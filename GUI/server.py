"""PEMA GUI Server v2.0 — HTTP API + WebSocket Progress"""
import json
import os
import socket
from pathlib import Path

try:
    from aiohttp import web
except ImportError:
    web = None

from .process_manager import ProcessManager


def find_free_port(start=18520, end=18530):
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("", port))
                return port
            except OSError:
                continue
    return start


class Server:
    def __init__(self):
        self.process_mgr = ProcessManager()
        self.port = find_free_port()
        self.project_root = Path(__file__).parent.parent
        self._ws_clients = set()
        self._current_status = {}
        self._logs = []
        self._max_logs = 500
        self.process_mgr.on_progress = self._on_progress
        self.process_mgr.on_log = self._on_log
        self.process_mgr.on_error = self._on_error
        self.process_mgr.on_done = self._on_done

    def _on_progress(self, msg):
        self._current_status["last_progress"] = msg

    def _on_log(self, msg):
        self._logs.append(msg)
        if len(self._logs) > self._max_logs:
            self._logs = self._logs[-self._max_logs:]

    def _on_error(self, msg):
        self._current_status["last_error"] = msg

    def _on_done(self, msg):
        self._current_status["last_done"] = msg
        self._current_status["running"] = False

    async def _broadcast(self, msg):
        dead = set()
        for ws in self._ws_clients:
            try:
                await ws.send_json(msg)
            except Exception:
                dead.add(ws)
        self._ws_clients -= dead

    def create_app(self):
        if web is None:
            raise ImportError("aiohttp required")
        app = web.Application()
        # WebSocket
        app.router.add_get("/ws/progress", self.ws_progress)
        # Core APIs
        app.router.add_get("/api/status", self.api_status)
        app.router.add_post("/api/generate", self.api_generate)
        app.router.add_post("/api/cancel", self.api_cancel)
        app.router.add_get("/api/validate", self.api_validate)
        # Config APIs
        app.router.add_get("/api/config", self.api_get_config)
        app.router.add_put("/api/config", self.api_put_config)
        app.router.add_post("/api/test-key", self.api_test_key)
        # Student APIs
        app.router.add_get("/api/students", self.api_get_students)
        app.router.add_post("/api/students", self.api_add_student)
        app.router.add_put("/api/students/{student_id}", self.api_update_student)
        app.router.add_delete("/api/students/{student_id}", self.api_delete_student)
        # File APIs
        app.router.add_get("/api/files/list", self.api_files_list)
        app.router.add_post("/api/files/upload", self.api_files_upload)
        # Image APIs
        app.router.add_get("/api/images/status", self.api_images_status)
        app.router.add_post("/api/images/generate", self.api_images_generate)
        # Audio APIs (v2.0)
        app.router.add_get("/api/audio/status", self.api_audio_status)
        app.router.add_post("/api/audio/generate", self.api_audio_generate)
        app.router.add_post("/api/audio/upload", self.api_audio_upload)
        app.router.add_post("/api/audio/qrcode", self.api_audio_qrcode)
        app.router.add_post("/api/audio/verify", self.api_audio_verify)
        # Preview APIs
        app.router.add_get("/api/preview/day/{day}", self.api_preview_day)
        app.router.add_get("/api/preview/cache-status", self.api_cache_status)
        app.router.add_get("/api/output/status", self.api_output_status)
        # Static files
        app.router.add_get("/", self.index_handler)
        app.router.add_static("/css/", Path(__file__).parent / "static" / "css")
        app.router.add_static("/js/", Path(__file__).parent / "static" / "js")
        app.router.add_static("/icons/", Path(__file__).parent / "static" / "icons")
        # 创建必要的静态文件目录（多学员目录结构下可能不存在）
        (self.project_root / "output" / "qrcode").mkdir(parents=True, exist_ok=True)
        (self.project_root / "output" / "images").mkdir(parents=True, exist_ok=True)
        app.router.add_static("/qrcode/", self.project_root / "output" / "qrcode")
        app.router.add_static("/images/", self.project_root / "output" / "images")
        # Middleware: no-cache for all static files (prevents PyWebView stale cache)
        app.middlewares.append(self._no_cache_middleware)
        return app

    @web.middleware
    async def _no_cache_middleware(self, request, handler):
        resp = await handler(request)
        path = request.path
        if path.startswith(("/css/", "/js/", "/icons/")):
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            resp.headers["Pragma"] = "no-cache"
        return resp

    async def index_handler(self, request):
        index_path = Path(__file__).parent / "static" / "index.html"
        return web.FileResponse(index_path)
    async def ws_progress(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._ws_clients.add(ws)
        try:
            async for msg in ws: pass
        finally:
            self._ws_clients.discard(ws)
        return ws
    async def api_status(self, request):
        status = self.process_mgr.get_status()
        status.update(self._current_status)
        return web.json_response(status)
    async def api_generate(self, request):
        params = await request.json()
        result = self.process_mgr.start_generation(params)
        return web.json_response(result)
    async def api_cancel(self, request):
        result = self.process_mgr.cancel()
        return web.json_response(result)
    async def api_validate(self, request):
        result = self.process_mgr.start_validation()
        return web.json_response(result)
    async def api_get_config(self, request):
        env_path = self.project_root / ".env"
        config = {}
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    config[key.strip()] = val.strip().strip(chr(34)).strip(chr(39))
        masked = {}
        raw = {}
        sensitive_keywords = ("KEY", "SECRET", "PASSWORD", "TOKEN")
        for k, v in config.items():
            raw[k] = v
            if any(s in k for s in sensitive_keywords):
                masked[k] = v[:4] + "****" + v[-4:] if len(v) > 8 else "****"
            else:
                masked[k] = v
        return web.json_response({"keys": list(config.keys()), "masked": masked, "raw": raw, "has_file": env_path.exists()})
    async def api_put_config(self, request):
        data = await request.json()
        env_path = self.project_root / ".env"
        existing = {}
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#") and not line.strip().startswith("import"):
                    k, _, v = line.partition("=")
                    existing[k.strip()] = v.strip()
        for k, v in data.items():
            existing[k] = v
        new_lines = []
        for k, v in existing.items():
            new_lines.append(k + "=" + chr(34) + v + chr(34))
        new_content = chr(10).join(new_lines) + chr(10)
        env_path.write_text(new_content, encoding="utf-8")
        return web.json_response({"status": "ok"})
    async def api_test_key(self, request):
        data = await request.json()
        key_name = data.get("key_name", "")
        env_path = self.project_root / ".env"
        key_value = ""
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith(key_name + "="):
                    key_value = line.split("=", 1)[1].strip().strip(chr(34)).strip(chr(39))
                    break
        if not key_value:
            return web.json_response({"connected": False, "msg": "key not configured"})
        try:
            import requests as req
            if "QH" in key_name:
                r = req.get("https://api.qhaigc.net/v1/models", headers={"Authorization": "Bearer " + key_value}, timeout=10)
            elif "DASHSCOPE" in key_name:
                r = req.get("https://dashscope.aliyuncs.com/api/v1/models", headers={"Authorization": "Bearer " + key_value}, timeout=10)
            else:
                r = req.get("https://token-plan-cn.xiaomimimo.com/v1/models", headers={"Authorization": "Bearer " + key_value}, timeout=10)
            return web.json_response({"connected": r.status_code == 200, "status_code": r.status_code})
        except Exception as e:
            return web.json_response({"connected": False, "msg": str(e)})

    # ══════════ Student APIs ══════════
    async def api_get_students(self, request):
        """获取学员列表"""
        import json as _json
        students_file = self.project_root / "GUI" / "students.json"
        if not students_file.exists():
            # 返回默认学员
            students = [
                {"id": "zhf", "name": "郑豪风", "input_dir": "示例/郑豪风定制材料/教材文本"},
                {"id": "akang", "name": "阿康", "input_dir": "示例/阿康/教材文本"},
                {"id": "hoz", "name": "Hoz", "input_dir": "示例/Hoz"},
            ]
        else:
            try:
                students = _json.loads(students_file.read_text(encoding="utf-8"))
            except:
                students = []
        
        # 统计每个学员的状态
        for s in students:
            sid = s["id"]
            cache_dir = self.project_root / ".cache" / sid
            output_dir = self.project_root / "output" / sid
            
            # 统计缓存天数
            cache_days = 0
            if cache_dir.exists():
                cache_days = len(list(cache_dir.glob("day_*_parsed.json")))
            s["cache_days"] = cache_days
            
            # 统计配图数量
            images_count = 0
            images_dir = output_dir / "images"
            if images_dir.exists():
                for day_dir in images_dir.iterdir():
                    if day_dir.is_dir():
                        images_count += len(list(day_dir.glob("*.png")))
            s["images_count"] = images_count
            
            # 统计音频数量
            audio_count = 0
            audio_dir = output_dir / "audio"
            if audio_dir.exists():
                for day_dir in audio_dir.iterdir():
                    if day_dir.is_dir():
                        audio_count += len(list(day_dir.glob("*.mp3")))
            s["audio_count"] = audio_count
            
            # 设置输出目录
            s["output_dir"] = f"output/{sid}"
        
        return web.json_response({"students": students})

    async def api_add_student(self, request):
        """添加新学员"""
        data = await request.json()
        name = data.get("name", "").strip()
        sid = data.get("id", "").strip()
        input_dir = data.get("input_dir", "").strip()
        
        if not name or not sid or not input_dir:
            return web.json_response({"error": "请填写完整信息"}, status=400)
        
        import json as _json
        students_file = self.project_root / "GUI" / "students.json"
        
        # 加载现有学员
        if students_file.exists():
            try:
                students = _json.loads(students_file.read_text(encoding="utf-8"))
            except:
                students = []
        else:
            students = []
        
        # 检查是否已存在
        if any(s["id"] == sid for s in students):
            return web.json_response({"error": f"学员ID '{sid}' 已存在"}, status=400)
        
        # 添加新学员
        students.append({
            "id": sid,
            "name": name,
            "input_dir": input_dir
        })
        
        # 保存
        students_file.write_text(_json.dumps(students, ensure_ascii=False, indent=2), encoding="utf-8")
        
        # 创建目录结构
        dirs_to_create = [
            self.project_root / "示例" / sid / "教材文本",
            self.project_root / "covers" / sid,
            self.project_root / ".cache" / sid,
            self.project_root / "output" / sid / "html",
            self.project_root / "output" / sid / "pdf",
            self.project_root / "output" / sid / "images",
            self.project_root / "output" / sid / "audio",
            self.project_root / "output" / sid / "player",
            self.project_root / "output" / sid / "qrcode",
        ]
        for d in dirs_to_create:
            d.mkdir(parents=True, exist_ok=True)
        
        return web.json_response({"status": "ok", "student": {"id": sid, "name": name}})

    async def api_update_student(self, request):
        """更新学员信息"""
        student_id = request.match_info["student_id"]
        data = await request.json()
        
        import json as _json
        students_file = self.project_root / "GUI" / "students.json"
        
        if not students_file.exists():
            return web.json_response({"error": "学员不存在"}, status=404)
        
        try:
            students = _json.loads(students_file.read_text(encoding="utf-8"))
        except:
            return web.json_response({"error": "读取学员数据失败"}, status=500)
        
        # 查找并更新
        for s in students:
            if s["id"] == student_id:
                if "name" in data:
                    s["name"] = data["name"]
                if "input_dir" in data:
                    s["input_dir"] = data["input_dir"]
                break
        else:
            return web.json_response({"error": "学员不存在"}, status=404)
        
        students_file.write_text(_json.dumps(students, ensure_ascii=False, indent=2), encoding="utf-8")
        return web.json_response({"status": "ok"})

    async def api_delete_student(self, request):
        """删除学员"""
        student_id = request.match_info["student_id"]
        
        import json as _json
        students_file = self.project_root / "GUI" / "students.json"
        
        if not students_file.exists():
            return web.json_response({"error": "学员不存在"}, status=404)
        
        try:
            students = _json.loads(students_file.read_text(encoding="utf-8"))
        except:
            return web.json_response({"error": "读取学员数据失败"}, status=500)
        
        # 查找并删除
        original_length = len(students)
        students = [s for s in students if s["id"] != student_id]
        
        if len(students) == original_length:
            return web.json_response({"error": "学员不存在"}, status=404)
        
        students_file.write_text(_json.dumps(students, ensure_ascii=False, indent=2), encoding="utf-8")
        return web.json_response({"status": "ok"})

    async def api_files_list(self, request):
        files = []
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            # 学员专属输入目录
            input_mapping = {
                "zhf": "示例/郑豪风定制材料/教材文本",
                "akang": "示例/阿康/教材文本",
            }
            input_dir = self.project_root / input_mapping.get(student, f"示例/{student}/教材文本")
            covers_dir = self.project_root / "covers" / student
        else:
            input_dir = self.project_root / "示例/郑豪风定制材料/教材文本"
            covers_dir = self.project_root / "covers"
        if input_dir.exists():
            for f in sorted(input_dir.glob("*.docx")):
                files.append({"name": f.name, "path": str(f), "type": "docx"})
        if covers_dir.exists():
            for f in covers_dir.iterdir():
                if f.suffix.lower() in (".png", ".jpg", ".jpeg"):
                    files.append({"name": f.name, "path": str(f), "type": "cover"})
        return web.json_response({"files": files, "student": student})
    async def api_files_upload(self, request):
        reader = await request.multipart()
        field = await reader.next()
        if not field:
            return web.json_response({"error": "no file"}, status=400)
        filename = field.filename
        data = await field.read()
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            input_mapping = {
                "zhf": "示例/郑豪风定制材料/教材文本",
                "akang": "示例/阿康/教材文本",
            }
            dest_dir = self.project_root / input_mapping.get(student, f"示例/{student}/教材文本")
        else:
            dest_dir = self.project_root / "示例/郑豪风定制材料/教材文本"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / filename
        dest.write_bytes(data)
        return web.json_response({"status": "ok", "path": str(dest), "student": student})
    async def api_images_status(self, request):
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            images_dir = self.project_root / "output" / student / "images"
        else:
            images_dir = self.project_root / "output" / "images"
        stats = {"total": 0, "days": {}, "student": student}
        if images_dir.exists():
            for day_dir in sorted(images_dir.iterdir()):
                if day_dir.is_dir():
                    count = len(list(day_dir.glob("*.png")))
                    stats["days"][day_dir.name] = count
                    stats["total"] += count
        return web.json_response(stats)
    async def api_images_generate(self, request):
        params = await request.json()
        result = self.process_mgr.start_image_generation(params)
        return web.json_response(result)

    # ══════════ Audio APIs (v2.0) ══════════
    AUDIO_MODULES = {
        "reading":    {"num": 6, "label": "阅读材料", "file": "reading_material"},
        "listening":  {"num": 7, "label": "听力材料", "file": "listening_material"},
        "roleplay":   {"num": 8, "label": "角色扮演", "file": "roleplay"},
        "speech":     {"num": 9, "label": "演讲框架", "file": "speech_framework"},
    }

    async def api_audio_status(self, request):
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            audio_dir = self.project_root / "output" / student / "audio"
            cache_dir = self.project_root / ".cache" / student
        else:
            audio_dir = self.project_root / "output" / "audio"
            cache_dir = self.project_root / ".cache"
        total_expected = 84  # 21 days * 4 modules
        generated = 0
        days_info = {}
        for day in range(1, 22):
            day_dir = audio_dir / f"day{day}"
            day_info = {"title": f"Day {day}", "modules": {}}
            # Try to get title from cache
            cache_path = cache_dir / f"day_{day}_parsed.json"
            if cache_path.exists():
                try:
                    data = json.loads(cache_path.read_text(encoding="utf-8"))
                    title = data.get("title", "")
                    if title:
                        import re
                        m = re.match(r"^(Day \d+:?\s*[^\(（]+)", title)
                        day_info["title"] = m.group(1).strip() if m else title.split("(")[0].split("（")[0].strip()
                except Exception:
                    pass
            for mod_key, mod_info in self.AUDIO_MODULES.items():
                num = mod_info["num"]
                file_key = mod_info.get("file", mod_key)
                filename = f"day{day}_m{num}_{file_key}.mp3"
                mod_path = day_dir / filename
                exists = mod_path.exists()
                duration = ""
                if exists:
                    generated += 1
                    try:
                        from pydub import AudioSegment
                        audio = AudioSegment.from_mp3(str(mod_path))
                        duration = str(round(len(audio) / 1000, 1))
                    except Exception:
                        duration = "?"
                day_info["modules"][mod_key] = {"exists": exists, "duration": duration}
            days_info[day] = day_info
        # Check OSS connectivity
        oss_connected = False
        try:
            from dotenv import load_dotenv
            load_dotenv(self.project_root / ".env")
            oss_connected = bool(os.getenv("ALIYUN_OSS_ACCESS_KEY"))
        except Exception:
            pass
        return web.json_response({
            "total_expected": total_expected,
            "generated": generated,
            "uploaded": 0,
            "oss_connected": oss_connected,
            "days": days_info,
            "student": student,
        })

    async def api_audio_generate(self, request):
        params = await request.json()
        result = self.process_mgr.start_audio_generation(params)
        return web.json_response(result)

    async def api_audio_upload(self, request):
        params = await request.json()
        result = self.process_mgr.start_audio_upload(params)
        return web.json_response(result)

    async def api_audio_qrcode(self, request):
        try:
            import sys
            from dotenv import load_dotenv
            load_dotenv(self.project_root / ".env")
            domain = os.getenv("ALIYUN_OSS_DOMAIN", "http://jkenglish.top")
            # 支持学员参数
            data = await request.json() if request.method == "POST" else {}
            student = data.get("student") or request.query.get("student")
            if student:
                url = f"{domain}/audio/{student}/index.html"
            else:
                url = f"{domain}/index.html"
            sys.path.insert(0, str(self.project_root))
            from upload_audio import AudioUploader
            uploader = AudioUploader(student=student)
            qr_path = uploader.generate_qrcode(url)
            return web.json_response({"status": "ok", "qrcode_path": str(qr_path), "url": url, "student": student})
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def api_audio_verify(self, request):
        try:
            # 支持学员参数
            student = request.query.get("student", None)
            if student:
                audio_dir = self.project_root / "output" / student / "audio"
            else:
                audio_dir = self.project_root / "output" / "audio"
            results = []
            for day in range(1, 22):
                day_dir = audio_dir / f"day{day}"
                if day_dir.exists():
                    mp3_files = list(day_dir.glob("*.mp3"))
                    results.append({"day": day, "count": len(mp3_files), "valid": len(mp3_files) >= 4})
            valid_days = sum(1 for r in results if r["valid"])
            return web.json_response({"status": "ok", "valid_days": valid_days, "total_days": 21, "details": results, "student": student})
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def api_preview_day(self, request):
        try:
            day = int(request.match_info["day"])
        except (ValueError, KeyError):
            return web.json_response({"error": "无效的天数参数"})
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            cache_path = self.project_root / ".cache" / student / f"day_{day}_parsed.json"
        else:
            cache_path = self.project_root / ".cache" / f"day_{day}_parsed.json"
        if not cache_path.exists():
            return web.json_response({"error": f"Day {day} 尚未解析，请先运行生成", "day": day})
        try:
            raw = cache_path.read_text(encoding="utf-8")
            data = json.loads(raw)
            # Summarize for preview
            vocab = data.get("vocabularies", [])
            ext_vocab = data.get("extended_vocabularies", [])
            expr = data.get("expressions", {})
            layers = {}
            if isinstance(expr, dict):
                for lk in ["layer1", "layer2", "layer3"]:
                    items = expr.get(lk, [])
                    layers[lk] = [{"pattern": it.get("pattern", ""), "example": it.get("example", "")} for it in items[:3]]
            # Collect images for this day
            images = []
            images_dir = self.project_root / "output" / "images" / f"day{day}"
            if images_dir.exists():
                for img in sorted(images_dir.glob("*.png")):
                    images.append({
                        "name": img.stem.replace("_", " ").title(),
                        "filename": img.name,
                        "url": f"/images/day{day}/{img.name}",
                    })
            return web.json_response({
                "day": day,
                "title": data.get("title", ""),
                "objectives": data.get("objectives", []),
                "vocab_count": len(vocab),
                "vocab_sample": [{"word": v.get("word", ""), "translation": v.get("translation", "")} for v in vocab[:5]],
                "ext_vocab_count": len(ext_vocab),
                "ext_sample": [{"word": v.get("word", ""), "translation": v.get("translation", "")} for v in ext_vocab[:3]],
                "layers": layers,
                "reading_len": len(data.get("reading_material", "")),
                "listening_len": len(data.get("listening_material", "")),
                "roleplay_len": len(data.get("roleplay_scenario", "")),
                "speech_len": len(data.get("speech_framework", "")),
                "test_len": len(data.get("daily_test", "")),
                "images": images,
            })
        except json.JSONDecodeError as e:
            return web.json_response({"error": f"缓存文件格式错误: {e}", "day": day})
        except Exception as e:
            return web.json_response({"error": f"预览加载异常: {e}", "day": day})

    async def api_cache_status(self, request):
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            cache_dir = self.project_root / ".cache" / student
        else:
            cache_dir = self.project_root / ".cache"
        result = {}
        for day in range(1, 22):
            p = cache_dir / f"day_{day}_parsed.json"
            if p.exists():
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    modules = 0
                    if data.get("objectives"): modules += 1
                    if data.get("timelines"): modules += 1
                    if data.get("vocabularies"): modules += 1
                    if data.get("extended_vocabularies"): modules += 1
                    if data.get("expressions"): modules += 1
                    if data.get("reading_material"): modules += 1
                    if data.get("listening_material"): modules += 1
                    if data.get("roleplay_scenario"): modules += 1
                    if data.get("speech_framework"): modules += 1
                    if data.get("daily_test"): modules += 1
                    result[day] = {"cached": True, "modules": modules, "total": 10}
                except:
                    result[day] = {"cached": True, "modules": 0, "total": 10}
            else:
                result[day] = {"cached": False, "modules": 0, "total": 10}
        return web.json_response(result)

    async def api_output_status(self, request):
        # 支持学员参数
        student = request.query.get("student", None)
        if student:
            output = self.project_root / "output" / student
        else:
            output = self.project_root / "output"
        result = {"html": [], "pdf": [], "images_total": 0, "student": student}
        html_dir = output / "html"
        if html_dir.exists():
            result["html"] = sorted([f.name for f in html_dir.glob("*.html")])
        pdf_dir = output / "pdf"
        if pdf_dir.exists():
            result["pdf"] = sorted([f.name for f in pdf_dir.glob("*.pdf")])
        images_dir = output / "images"
        if images_dir.exists():
            for d in images_dir.iterdir():
                if d.is_dir():
                    result["images_total"] += len(list(d.glob("*.png")))
        merged = output / "complete_textbook.pdf"
        result["merged_exists"] = merged.exists()
        result["merged_size_mb"] = round(merged.stat().st_size / 1024 / 1024, 1) if merged.exists() else 0
        return web.json_response(result)
    def run(self):
        app = self.create_app()
        print(f"PEMA GUI Server on http://localhost:{self.port}")
        web.run_app(app, host="localhost", port=self.port, print=None)


def main():
    Server().run()


if __name__ == "__main__":
    main()
