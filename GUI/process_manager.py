"""
子进程管理器 - 管理 batch_generate.py 等子进程
通过 stdout JSON 协议与前端通信
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Any, Optional


class ProcessManager:
    def __init__(self):
        self.process = None
        self.reader_thread = None
        self.on_progress = None
        self.on_log = None
        self.on_error = None
        self.on_done = None
        self.on_heartbeat = None
        self._running = False
        self._last_heartbeat = time.time()
        self._heartbeat_thread = None
        self._lock = threading.Lock()

    @property
    def is_running(self):
        return self._running and self.process and self.process.poll() is None

    def start_generation(self, params):
        with self._lock:
            if self.is_running:
                return {"error": "task already running"}
            project_root = Path(__file__).parent.parent
            cmd = [
                sys.executable, str(project_root / "batch_generate.py"),
                "--start", str(params.get("start_day", 1)),
                "--end", str(params.get("end_day", 21)),
                "--json-log",
            ]
            if params.get("use_ai"): cmd.append("--ai")
            if params.get("force"): cmd.append("--force")
            if params.get("no_images"): cmd.append("--no-images")
            if params.get("direct_pdf"): cmd.append("--direct-pdf")
            if params.get("html_only"): cmd.append("--html-only")
            if params.get("student"): cmd.extend(["--student", params["student"]])
            if params.get("cover_job"): cmd.extend(["--cover-job", params["cover_job"]])
            if params.get("cover_logo"): cmd.extend(["--cover-logo", params["cover_logo"]])
            if params.get("input_dir"): cmd.extend(["--input", params["input_dir"]])
            if params.get("output_dir"): cmd.extend(["--output", params["output_dir"]])
            try:
                self.process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1, cwd=str(project_root),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._running = True
                self._last_heartbeat = time.time()
                self.reader_thread = threading.Thread(target=self._read_output, daemon=True)
                self.reader_thread.start()
                self._heartbeat_thread = threading.Thread(target=self._heartbeat_monitor, daemon=True)
                self._heartbeat_thread.start()
                return {"status": "started", "pid": self.process.pid}
            except Exception as e:
                self._running = False
                return {"error": str(e)}

    def start_image_generation(self, params):
        with self._lock:
            if self.is_running:
                return {"error": "task already running"}
            project_root = Path(__file__).parent.parent
            cmd = [sys.executable, str(project_root / "generate_images.py"), "--json-log"]
            if params.get("day"): cmd.extend(["--day", str(params["day"])])
            if params.get("start_day") and params.get("end_day"):
                cmd.extend(["--start", str(params["start_day"]), "--end", str(params["end_day"])])
            try:
                self.process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1, cwd=str(project_root),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._running = True
                self._last_heartbeat = time.time()
                self.reader_thread = threading.Thread(target=self._read_output, daemon=True)
                self.reader_thread.start()
                return {"status": "started", "pid": self.process.pid}
            except Exception as e:
                self._running = False
                return {"error": str(e)}

    def start_audio_generation(self, params):
        with self._lock:
            if self.is_running:
                return {"error": "task already running"}
            project_root = Path(__file__).parent.parent
            cmd = [sys.executable, str(project_root / "generate_audio.py"), "--json-log"]
            if params.get("student"): cmd.extend(["--student", params["student"]])
            if params.get("day"):
                cmd.extend(["--day", str(params["day"])])
            if params.get("start_day") and params.get("end_day"):
                cmd.extend(["--start", str(params["start_day"]), "--end", str(params["end_day"])])
            try:
                self.process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1, cwd=str(project_root),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._running = True
                self._last_heartbeat = time.time()
                self.reader_thread = threading.Thread(target=self._read_output, daemon=True)
                self.reader_thread.start()
                return {"status": "started", "pid": self.process.pid}
            except Exception as e:
                self._running = False
                return {"error": str(e)}

    def start_audio_upload(self, params):
        with self._lock:
            if self.is_running:
                return {"error": "task already running"}
            project_root = Path(__file__).parent.parent
            cmd = [sys.executable, str(project_root / "upload_audio.py"), "--json-log"]
            if params.get("student"): cmd.extend(["--student", params["student"]])
            if params.get("day"):
                cmd.extend(["--day", str(params["day"])])
            if params.get("start_day") and params.get("end_day"):
                cmd.extend(["--start", str(params["start_day"]), "--end", str(params["end_day"])])
            try:
                self.process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1, cwd=str(project_root),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._running = True
                self._last_heartbeat = time.time()
                self.reader_thread = threading.Thread(target=self._read_output, daemon=True)
                self.reader_thread.start()
                return {"status": "started", "pid": self.process.pid}
            except Exception as e:
                self._running = False
                return {"error": str(e)}

    def start_validation(self):
        with self._lock:
            if self.is_running:
                return {"error": "task already running"}
            project_root = Path(__file__).parent.parent
            cmd = [sys.executable, str(project_root / "validate_all_content.py"), "--json-log"]
            try:
                self.process = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1, cwd=str(project_root),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._running = True
                self._last_heartbeat = time.time()
                self.reader_thread = threading.Thread(target=self._read_output, daemon=True)
                self.reader_thread.start()
                return {"status": "started", "pid": self.process.pid}
            except Exception as e:
                self._running = False
                return {"error": str(e)}

    def cancel(self):
        with self._lock:
            if not self.is_running:
                return {"status": "not_running"}
            try:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2)
                self._running = False
                return {"status": "cancelled"}
            except Exception as e:
                return {"error": str(e)}

    def get_status(self):
        if not self.process:
            return {"running": False, "status": "idle"}
        poll = self.process.poll()
        if poll is None:
            return {"running": True, "status": "running", "pid": self.process.pid}
        else:
            self._running = False
            return {"running": False, "status": "completed" if poll == 0 else "failed", "exit_code": poll}

    def _read_output(self):
        try:
            for line in self.process.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    msg = {"type": "log", "level": "info", "msg": line}
                msg_type = msg.get("type", "log")
                if msg_type == "progress" and self.on_progress:
                    self.on_progress(msg)
                elif msg_type == "log" and self.on_log:
                    self.on_log(msg)
                elif msg_type == "error" and self.on_error:
                    self.on_error(msg)
                elif msg_type == "done" and self.on_done:
                    self.on_done(msg)
                    self._running = False
                elif msg_type == "heartbeat":
                    self._last_heartbeat = time.time()
                    if self.on_heartbeat:
                        self.on_heartbeat(msg)
        except Exception:
            pass
        finally:
            self._running = False

    def _heartbeat_monitor(self):
        while self._running:
            time.sleep(3)
            if time.time() - self._last_heartbeat > 10:
                if self.on_error:
                    self.on_error({"type": "error", "code": "HEARTBEAT_TIMEOUT", "msg": "heartbeat timeout", "recoverable": True})
                break
