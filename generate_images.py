"""
PEMA 单词配图生成模块
通过启航API (seedream-5) 为每天的单词生成纯视觉配图

用法:
  python generate_images.py --student hoz                # 生成所有天的图片
  python generate_images.py --student hoz --start 3 --end 5  # 生成第3-5天
  python generate_images.py --student hoz --scan         # 扫描损坏图片
  python generate_images.py --student hoz --replace      # 清除损坏图片并重新生成
  python generate_images.py --student hoz --workers 6    # 指定并发数
"""

import os
import sys
import json
import time
import glob
import shutil
import hashlib
import base64
import logging
import argparse
import subprocess
import re
import threading
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── 日志 ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("gen_images")

# ── API 配置 ──────────────────────────────────────────
API_BASE = "https://api.qhaigc.net/v1"
API_MODEL = "seedream-5"
API_TIMEOUT = 240          # 秒：单次API请求超时
CURL_CONNECT_TIMEOUT = 30  # 秒：curl连接超时
CURL_TOTAL_TIMEOUT = 180   # 秒：curl下载总超时
MAX_RETRIES = 3            # 每张图最大重试次数
CDN_DL_TIMEOUT = 120       # 秒：CDN下载超时
MIN_IMAGE_SIZE = 10240     # 10KB 最小有效图片大小


def _load_api_key() -> str:
    """从 .env 文件加载 QH_API_KEY"""
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("QH_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
                if key and not key.startswith("your_"):
                    return key
    # 也尝试环境变量
    return os.environ.get("QH_API_KEY", "")


# ── PNG 完整性检查 ────────────────────────────────────
def _check_png_integrity(filepath: str) -> bool:
    """检查PNG文件是否完整（末尾有IEND标记）"""
    try:
        size = os.path.getsize(filepath)
        if size < MIN_IMAGE_SIZE:
            return False
        with open(filepath, "rb") as f:
            f.seek(-12, 2)  # 移动到文件末尾前12字节
            tail = f.read(12)
            return b"IEND" in tail
    except (OSError, IOError):
        return False


def _is_real_image(filepath: str) -> bool:
    """判断文件是否为真实有效的图片（大小+完整性）"""
    if not os.path.isfile(filepath):
        return False
    return _check_png_integrity(filepath)


# ── 图片生成器 ────────────────────────────────────────
class ImageGenerator:
    """通过启航API seedream-5 生成单词配图"""

    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else Path(__file__).parent
        self.api_key = _load_api_key()
        if not self.api_key:
            log.error("未找到 QH_API_KEY，请在 .env 中配置")
            sys.exit(1)
        self.session_hash = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]
        self._request_count = 0
        self._error_count = 0

    def _call_api(self, prompt: str, word: str) -> Optional[str]:
        """
        调用启航API生成图片，返回CDN图片URL或None

        prompt: 纯视觉描述（不包含文字指令）
        """
        # 构建更丰富的prompt用于seedream-5
        full_prompt = (
            f"High quality illustration, {prompt}, "
            f"clean background, vibrant colors, no text, no letters, no words, "
            f"no watermark, professional digital art style, 1024x1024"
        )

        payload = json.dumps({
            "model": API_MODEL,
            "messages": [
                {"role": "user", "content": full_prompt}
            ],
        })

        cmd = [
            "curl", "-s", "--max-time", str(API_TIMEOUT),
            "-X", "POST",
            f"{API_BASE}/chat/completions",
            "-H", "Content-Type: application/json",
            "-H", f"Authorization: Bearer {self.api_key}",
            "-d", payload,
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=API_TIMEOUT + 30,
                encoding="utf-8",
                errors="replace",
            )
            self._request_count += 1

            if result.returncode != 0:
                log.warning(f"  [{word}] curl exit code {result.returncode}")
                return None

            resp = json.loads(result.stdout)

            # 检查API错误
            if "error" in resp:
                err_msg = resp["error"].get("message", str(resp["error"]))
                log.warning(f"  [{word}] API错误: {err_msg}")
                # 429 限速：等待后返回None（让调用方重试）
                if "429" in str(resp.get("error", {})) or "rate" in err_msg.lower():
                    log.info(f"  [{word}] 触发限速，等待10秒...")
                    time.sleep(10)
                return None

            # 提取图片URL - seedream-5通过chat completions返回
            choices = resp.get("choices", [])
            if not choices:
                log.warning(f"  [{word}] API返回空choices")
                return None

            message = choices[0].get("message", {})
            content = message.get("content", "")

            # 尝试从content中提取图片URL
            if isinstance(content, str):
                # 可能直接是URL
                if content.startswith("http"):
                    return content.strip()
                # 可能在markdown图片语法中
                urls = re.findall(r'!\[.*?\]\((https?://[^)]+)\)', content)
                if urls:
                    return urls[0]
                # 也尝试找裸URL
                urls = re.findall(r'(https?://[^\s<>"]+\.(?:png|jpg|jpeg|webp))', content)
                if urls:
                    return urls[0]
                # 检查是否有inline_data (Gemini风格)
                log.debug(f"  [{word}] content长度={len(content)}, 前200字: {content[:200]}")

            # 检查是否有images字段
            images = resp.get("images", [])
            if images:
                img = images[0]
                if isinstance(img, dict):
                    return img.get("url") or img.get("b64_json")
                return str(img)

            # 检查 data 字段（某些API格式）
            data = resp.get("data", [])
            if data:
                img = data[0]
                if isinstance(img, dict):
                    return img.get("url") or img.get("b64_json")
                return str(img)

            log.warning(f"  [{word}] 无法从响应中提取图片URL")
            log.debug(f"  [{word}] 完整响应keys: {list(resp.keys())}")
            return None

        except subprocess.TimeoutExpired:
            log.warning(f"  [{word}] API请求超时 ({API_TIMEOUT}s)")
            self._error_count += 1
            return None
        except json.JSONDecodeError as e:
            log.warning(f"  [{word}] 响应JSON解析失败: {e}")
            self._error_count += 1
            return None
        except Exception as e:
            log.warning(f"  [{word}] API调用异常: {e}")
            self._error_count += 1
            return None

    def _curl_download(self, url: str, filepath: str) -> bool:
        """使用curl下载图片，带重试和完整性验证"""
        tmp_path = filepath + ".tmp"

        for attempt in range(3):
            try:
                result = subprocess.run(
                    [
                        "curl", "-sS", "-L",
                        "--max-time", str(CURL_TOTAL_TIMEOUT),
                        "--connect-timeout", str(CURL_CONNECT_TIMEOUT),
                        "--retry", "2",
                        "--retry-delay", "3",
                        "-o", tmp_path,
                        url,
                    ],
                    capture_output=True,
                    text=True,
                    timeout=CURL_TOTAL_TIMEOUT + 30,
                    encoding="utf-8",
                    errors="replace",
                )

                if result.returncode != 0:
                    log.warning(f"    curl下载失败 (attempt {attempt+1}): {result.stderr[:200]}")
                    time.sleep(2)
                    continue

                # 验证下载的文件
                if _check_png_integrity(tmp_path):
                    # 文件完整，替换目标文件
                    if os.path.exists(filepath):
                        os.remove(filepath)
                    os.rename(tmp_path, filepath)
                    return True
                else:
                    size = os.path.getsize(tmp_path) if os.path.exists(tmp_path) else 0
                    log.warning(f"    PNG不完整 (attempt {attempt+1}): {size} bytes, 缺少IEND")
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                    time.sleep(2)
                    continue

            except subprocess.TimeoutExpired:
                log.warning(f"    curl下载超时 (attempt {attempt+1})")
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                time.sleep(2)
                continue
            except Exception as e:
                log.warning(f"    curl下载异常 (attempt {attempt+1}): {e}")
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                time.sleep(2)
                continue

        return False

    def generate_word_image(
        self, word: str, prompt: str, save_path: str, meaning: str = ""
    ) -> bool:
        """
        为单个单词生成配图

        Args:
            word: 英文单词
            prompt: 图片生成提示词
            save_path: 保存路径（PNG）
            meaning: 中文释义（仅用于日志）
        Returns:
            是否生成成功
        """
        # 检查是否已存在且有效
        if _is_real_image(save_path):
            log.debug(f"  [{word}] 已存在，跳过")
            return True

        # 确保目录存在
        os.makedirs(os.path.dirname(save_path), exist_ok=True)

        for attempt in range(1, MAX_RETRIES + 1):
            log.info(f"  [{word}] 生成中 (attempt {attempt}/{MAX_RETRIES})...")

            # 调用API获取URL
            image_url = self._call_api(prompt, word)

            if not image_url:
                if attempt < MAX_RETRIES:
                    wait = attempt * 5
                    log.info(f"  [{word}] {wait}秒后重试...")
                    time.sleep(wait)
                continue

            # 如果返回的是base64
            if image_url.startswith("data:") or len(image_url) > 1000 and not image_url.startswith("http"):
                try:
                    b64_data = image_url
                    if "," in b64_data:
                        b64_data = b64_data.split(",", 1)[1]
                    img_bytes = base64.b64decode(b64_data)
                    with open(save_path, "wb") as f:
                        f.write(img_bytes)
                    if _is_real_image(save_path):
                        return True
                    log.warning(f"  [{word}] base64图片不完整")
                except Exception as e:
                    log.warning(f"  [{word}] base64解码失败: {e}")
                if attempt < MAX_RETRIES:
                    time.sleep(3)
                continue

            # 使用curl下载CDN图片
            if self._curl_download(image_url, save_path):
                return True

            if attempt < MAX_RETRIES:
                wait = attempt * 5
                log.info(f"  [{word}] 下载失败，{wait}秒后重试...")
                time.sleep(wait)

        log.error(f"  [{word}] 生成失败（已重试{MAX_RETRIES}次）")
        self._error_count += 1
        return False

    def generate_day_images(
        self,
        student: str,
        day_num: int,
        force: bool = False,
        workers: int = 5,
    ) -> Tuple[int, int]:
        """
        生成某天所有单词的配图

        Returns: (成功数, 失败数)
        """
        from src.student_config import get_student_paths
        paths = get_student_paths(student)

        # 读取解析缓存
        cache_file = Path(paths["cache_dir"]) / f"day_{day_num}_parsed.json"
        if not cache_file.exists():
            log.error(f"  缓存文件不存在: {cache_file}")
            return 0, 0

        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # 收集所有需要生成图片的单词
        words_to_gen = []
        for section_key in ["vocabularies", "extended_vocabularies"]:
            for item in data.get(section_key, []):
                word = item.get("word", "").strip()
                prompt = item.get("prompt", "").strip()
                meaning = item.get("meaning", "").strip()
                if not word or not prompt:
                    continue
                # 文件名：替换不安全字符
                safe_name = word.replace("/", "_").replace(" ", "_").replace("'", "")
                save_path = os.path.join(paths["output_dir"], "images", f"day{day_num}", f"{safe_name}.png")

                # 如果文件已存在且有效，跳过（除非force）
                if not force and _is_real_image(save_path):
                    continue

                words_to_gen.append({
                    "word": word,
                    "prompt": prompt,
                    "meaning": meaning,
                    "save_path": save_path,
                })

        if not words_to_gen:
            log.info(f"  Day {day_num}: 所有图片已存在，无需生成")
            return 0, 0

        log.info(f"  Day {day_num}: 需要生成 {len(words_to_gen)} 张图片")

        # 使用线程池并发生成
        success = 0
        failed = 0
        start_time = time.time()

        def gen_one(item):
            ok = self.generate_word_image(
                item["word"], item["prompt"], item["save_path"], item["meaning"]
            )
            return ok, item["word"]

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(gen_one, item): item for item in words_to_gen}
            for i, future in enumerate(as_completed(futures), 1):
                try:
                    ok, word = future.result(timeout=API_TIMEOUT + 60)
                    if ok:
                        success += 1
                    else:
                        failed += 1
                except Exception as e:
                    failed += 1
                    log.warning(f"  任务异常: {e}")

                # 进度日志
                total_done = success + failed
                if total_done % 5 == 0 or total_done == len(words_to_gen):
                    elapsed = time.time() - start_time
                    rate = total_done / (elapsed / 60) if elapsed > 0 else 0
                    log.info(
                        f"  Day {day_num} 进度: {total_done}/{len(words_to_gen)} "
                        f"(成功{success} 失败{failed}) [{rate:.1f}/min]"
                    )

        elapsed = time.time() - start_time
        log.info(
            f"  Day {day_num} 完成: 成功{success} 失败{failed} "
            f"(耗时 {elapsed:.0f}s)"
        )
        return success, failed

    def _collect_all_tasks(
        self, student: str, start_day: int, end_day: int, force: bool
    ) -> List[dict]:
        """收集所有天的待生成任务到一个扁平列表"""
        from src.student_config import get_student_paths
        paths = get_student_paths(student)
        all_tasks = []

        for day in range(start_day, end_day + 1):
            cache_file = Path(paths["cache_dir"]) / f"day_{day}_parsed.json"
            if not cache_file.exists():
                log.warning(f"  Day {day}: 缓存文件不存在，跳过")
                continue

            with open(cache_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            for section_key in ["vocabularies", "extended_vocabularies"]:
                for item in data.get(section_key, []):
                    word = item.get("word", "").strip()
                    prompt = item.get("prompt", "").strip()
                    meaning = item.get("meaning", "").strip()
                    if not word or not prompt:
                        continue
                    safe_name = word.replace("/", "_").replace(" ", "_").replace("'", "")
                    save_path = os.path.join(
                        paths["output_dir"], "images", f"day{day}", f"{safe_name}.png"
                    )
                    # 已存在且有效 → 跳过
                    if not force and _is_real_image(save_path):
                        continue
                    all_tasks.append({
                        "day": day,
                        "word": word,
                        "prompt": prompt,
                        "meaning": meaning,
                        "save_path": save_path,
                    })
        return all_tasks

    def generate_all(
        self,
        student: str,
        start_day: int = 1,
        end_day: int = 21,
        force: bool = False,
        workers: int = 5,
    ) -> Dict[str, int]:
        """
        并发生成多天的所有单词配图

        将所有天的任务合并到一个全局 ThreadPoolExecutor，
        最大并发数由 workers 控制（默认5）。
        """
        log.info(f"开始为 [{student}] 生成 Day {start_day}-{end_day} 图片")
        log.info(f"最大并发: {workers}, 强制覆盖: {force}")

        # ── 1) 一次性收集所有待生成任务 ─────────────────
        all_tasks = self._collect_all_tasks(student, start_day, end_day, force)
        total = len(all_tasks)
        if total == 0:
            log.info("所有图片已存在，无需生成")
            return {"success": 0, "failed": 0}

        # 统计每天的任务数
        day_counts: Dict[int, int] = {}
        for t in all_tasks:
            day_counts[t["day"]] = day_counts.get(t["day"], 0) + 1
        days_str = ", ".join(f"Day{d}({c})" for d, c in sorted(day_counts.items()))
        log.info(f"共 {total} 张图片待生成 [{days_str}]")

        # ── 2) 线程安全计数器 ────────────────────────────
        lock = threading.Lock()
        counter = {"success": 0, "failed": 0}
        start_time = time.time()
        failed_words: List[str] = []              # 记录失败单词

        # ── 3) 实时进度打印函数 ──────────────────────────
        def _print_progress(word: str, ok: bool, day: int):
            elapsed = time.time() - start_time
            total_done = counter["success"] + counter["failed"]
            pct = total_done / total * 100
            rate = total_done / (elapsed / 60) if elapsed > 0 else 0
            eta_min = (total - total_done) / rate if rate > 0 else 0
            status = "✓" if ok else "✗"
            log.info(
                f"  [{status}] Day{day} {word}  "
                f"| {total_done}/{total} ({pct:.0f}%) "
                f"| 成功{counter['success']} 失败{counter['failed']} "
                f"| {rate:.1f}张/min ETA {eta_min:.1f}min"
            )

        # ── 4) 信号量 + 单任务执行（线程安全） ─────────────
        api_semaphore = threading.Semaphore(workers)

        def _run_one(task: dict) -> bool:
            api_semaphore.acquire()
            try:
                ok = self.generate_word_image(
                    task["word"], task["prompt"], task["save_path"], task["meaning"]
                )
                with lock:
                    if ok:
                        counter["success"] += 1
                    else:
                        counter["failed"] += 1
                        failed_words.append(f"Day{task['day']}:{task['word']}")
                    _print_progress(task["word"], ok, task["day"])
                return ok
            finally:
                api_semaphore.release()

        # ── 5) 全局线程池，一次性提交所有任务 ─────────────
        log.info(f"\n{'='*50}")
        log.info(f"启动 {workers} 个并发线程...")
        log.info(f"{'='*50}\n")

        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="img") as pool:
            future_map = {pool.submit(_run_one, t): t for t in all_tasks}
            for future in as_completed(future_map):
                task = future_map[future]
                try:
                    future.result(timeout=API_TIMEOUT * MAX_RETRIES + 120)
                except Exception as e:
                    with lock:
                        counter["failed"] += 1
                        failed_words.append(f"Day{task['day']}:{task['word']}")
                    log.error(f"  [!] Day{task['day']} {task['word']} 任务异常: {e}")

        # ── 6) 汇总报告 ─────────────────────────────────
        total_elapsed = time.time() - start_time
        log.info(f"\n{'='*50}")
        log.info(f"全部完成!")
        log.info(f"  成功: {counter['success']}, 失败: {counter['failed']}")
        log.info(f"  总耗时: {total_elapsed:.0f}s ({total_elapsed/60:.1f}min)")
        if failed_words:
            log.info(f"  失败列表: {', '.join(failed_words[:20])}")
            if len(failed_words) > 20:
                log.info(f"  ...等共 {len(failed_words)} 个")
        log.info(f"  API调用次数: {self._request_count}")
        log.info(f"{'='*50}")

        return {"success": counter["success"], "failed": counter["failed"]}

    def scan_broken(self, student: str, start_day: int = 1, end_day: int = 21) -> List[str]:
        """扫描所有天的图片，返回损坏/无效的图片路径列表"""
        from src.student_config import get_student_paths
        paths = get_student_paths(student)
        images_dir = Path(paths["output_dir"]) / "images"

        broken = []
        total = 0
        for day in range(start_day, end_day + 1):
            day_dir = images_dir / f"day{day}"
            if not day_dir.exists():
                continue
            for img in day_dir.glob("*.png"):
                total += 1
                if not _is_real_image(str(img)):
                    broken.append(str(img))
                    log.info(f"  [损坏] Day {day}: {img.name} "
                             f"({os.path.getsize(str(img))} bytes)")

        log.info(f"\n扫描完成: {total} 张图片, {len(broken)} 张损坏")
        return broken

    def replace_broken(self, student: str, start_day: int = 1, end_day: int = 21,
                       workers: int = 5) -> Dict[str, int]:
        """删除损坏图片，重新生成"""
        broken = self.scan_broken(student, start_day, end_day)
        if not broken:
            log.info("没有损坏的图片")
            return {"success": 0, "failed": 0}

        # 删除损坏图片
        for path in broken:
            os.remove(path)
            log.info(f"  已删除: {os.path.basename(path)}")

        # 重新生成
        return self.generate_all(student, start_day, end_day, force=True, workers=workers)


# ── CLI ───────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="PEMA 单词配图生成 (启航API seedream-5)"
    )
    parser.add_argument("--student", "-s", default="hoz", help="学员名称")
    parser.add_argument("--start", type=int, default=1, help="起始天数 (默认1)")
    parser.add_argument("--end", type=int, default=21, help="结束天数 (默认21)")
    parser.add_argument("--workers", "-w", type=int, default=5, help="最大并发数 (默认5)")
    parser.add_argument("--force", "-f", action="store_true", help="强制重新生成已存在的图片")
    parser.add_argument("--scan", action="store_true", help="仅扫描损坏图片")
    parser.add_argument("--replace", action="store_true", help="删除损坏图片并重新生成")
    parser.add_argument("--debug", action="store_true", help="启用调试日志")

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    gen = ImageGenerator()

    if args.scan:
        gen.scan_broken(args.student, args.start, args.end)
    elif args.replace:
        gen.replace_broken(args.student, args.start, args.end, args.workers)
    else:
        gen.generate_all(args.student, args.start, args.end, args.force, args.workers)


if __name__ == "__main__":
    main()
