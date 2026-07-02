"""
Regenerate all 21 days HTML + render PDF + merge into final textbook with page numbers.

Robustness improvements (v6.0):
  - logging module with timestamps (replaces print)
  - argparse --student / --start / --end CLI params
  - try-except at every I/O boundary (JSON, HTML, PDF, PIL)
  - context-managed resources (PIL Images, BytesIO, PdfMerger)
  - retry mechanism for Playwright PDF rendering
  - failure tracking with final summary
  - input validation (student name, directories, JSON structure)
  - temp file cleanup in finally blocks
"""
import argparse
import io
import json
import logging
import os
import sys
import time
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("render_pdfs")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
TOTAL_DAYS = 21
MIN_IMAGE_SIZE = 10_000  # bytes – skip placeholder images
PDF_RENDER_TIMEOUT = 60_000  # ms
PDF_RENDER_RETRIES = 2


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _validate_student(student: str) -> Path:
    """Return project root and validate that essential dirs exist."""
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root / "src"))
    from student_config import get_student_paths

    paths_dict = get_student_paths(student)
    cache_dir = Path(paths_dict["cache_dir"])
    output_dir = Path(paths_dict["output_dir"])

    if not cache_dir.exists():
        log.warning("Cache dir %s does not exist – some days may be skipped", cache_dir)
    if not output_dir.exists():
        log.info("Creating output dir %s", output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    return paths_dict


def _load_json(path: Path) -> dict | None:
    """Safely load a JSON file; return None on any error."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        log.error("Corrupt JSON %s: %s", path.name, exc)
    except OSError as exc:
        log.error("Cannot read %s: %s", path.name, exc)
    return None


def _validate_day_data(data: dict, day_num: int) -> bool:
    """Check that a parsed-day JSON has the minimum expected keys."""
    required_keys = ("vocabularies", "expressions")
    missing = [k for k in required_keys if k not in data]
    if missing:
        log.warning("Day%d JSON missing keys: %s", day_num, missing)
        # Not fatal – we still try to render
    return True


def _safe_file_size(path: Path) -> int:
    """Return file size in bytes, or 0 on error."""
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _cleanup_temp_files(*paths: Path):
    """Best-effort unlink of temporary files."""
    for p in paths:
        try:
            if p and p.exists():
                p.unlink()
        except OSError as exc:
            log.warning("Could not delete temp file %s: %s", p, exc)


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def prepare_template_data(data: dict, day_num: int, cache_dir: Path, output_dir: Path):
    """Prepare template data from cached JSON, matching BatchGenerator.prepare_template_data."""
    from batch_generate import BatchGenerator
    gen = BatchGenerator.__new__(BatchGenerator)
    gen.cache_dir = cache_dir
    gen.output_dir = output_dir
    return gen.prepare_template_data(data)


def regenerate_html(day_num: int, cache_dir: Path, html_dir: Path,
                    images_dir: Path, output_dir: Path, env) -> bool:
    """Regenerate HTML for a single day from cache + new template. Returns True on success."""
    json_path = cache_dir / f"day_{day_num}_parsed.json"
    if not json_path.exists():
        log.warning("Day%d cache not found – skipping", day_num)
        return False

    data = _load_json(json_path)
    if data is None:
        return False

    _validate_day_data(data, day_num)

    # Attach image paths
    day_images_dir = images_dir / f"day{day_num}"
    for vocab in data.get("vocabularies", []) + data.get("extended_vocabularies", []):
        word = vocab.get("word", "")
        if not word:
            continue
        safe_word = word.replace("/", "_").replace(" ", "_").replace("'", "")
        img_path = day_images_dir / f"{safe_word}.png"
        if img_path.exists() and _safe_file_size(img_path) > MIN_IMAGE_SIZE:
            vocab["image_path"] = str(img_path.absolute())

    try:
        template_data = prepare_template_data(data, day_num, cache_dir, output_dir)
        template_data["day"] = day_num
        template_data["css_variables"] = ""
    except Exception as exc:
        log.error("Day%d template data preparation failed: %s", day_num, exc)
        return False

    try:
        template = env.get_template("day_pdf_replica.html")
        html = template.render(**template_data)
    except Exception as exc:
        log.error("Day%d Jinja2 render failed: %s", day_num, exc)
        return False

    try:
        html_path = html_dir / f"day{day_num}.html"
        html_path.write_text(html, encoding="utf-8")
    except OSError as exc:
        log.error("Day%d HTML write failed: %s", day_num, exc)
        return False

    return True


def create_page_number_overlay(page_num: int, page_width: float, page_height: float) -> io.BytesIO:
    """Create a single-page PDF with just a page number at bottom center."""
    from reportlab.pdfgen import canvas as rl_canvas

    buf = io.BytesIO()
    try:
        c = rl_canvas.Canvas(buf, pagesize=(page_width, page_height))
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(0.4, 0.4, 0.4)
        x = page_width / 2
        y = 42
        c.drawCentredString(x, y, str(page_num))
        c.save()
        buf.seek(0)
    except Exception:
        buf.close()
        raise
    return buf


def add_page_numbers(input_pdf_path: Path, output_pdf_path: Path,
                     num_skip_pages: int) -> int:
    """
    Add page numbers to a PDF, skipping the first *num_skip_pages*.
    Returns the number of numbered pages.
    """
    from PyPDF2 import PdfReader, PdfWriter

    reader = PdfReader(str(input_pdf_path))
    writer = PdfWriter()
    page_number = 1

    for i, page in enumerate(reader.pages):
        if i < num_skip_pages:
            writer.add_page(page)
        else:
            try:
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)

                overlay_buf = create_page_number_overlay(page_number, page_width, page_height)
                overlay_reader = PdfReader(overlay_buf)
                overlay_page = overlay_reader.pages[0]
                page.merge_page(overlay_page)

                writer.add_page(page)
                page_number += 1
            except Exception as exc:
                log.warning("Page-number overlay failed for page %d: %s", i + 1, exc)
                writer.add_page(page)  # add without number rather than skip

    try:
        with open(output_pdf_path, "wb") as f:
            writer.write(f)
    except OSError as exc:
        log.error("Failed to write numbered PDF %s: %s", output_pdf_path, exc)
        raise

    return page_number - 1


def _render_single_pdf(browser, day: int, html_dir: Path, pdf_dir: Path) -> Path | None:
    """Render a single day's HTML to PDF with retry. Returns path on success."""
    html_path = html_dir / f"day{day}.html"
    pdf_path = pdf_dir / f"day{day}.pdf"

    if not html_path.exists():
        log.warning("Day%d HTML not found – skipping", day)
        return None

    abs_path = str(html_path.resolve()).replace("\\", "/")

    for attempt in range(1, PDF_RENDER_RETRIES + 1):
        page = None
        try:
            page = browser.new_page()
            page.goto(f"file:///{abs_path}", wait_until="networkidle", timeout=PDF_RENDER_TIMEOUT)
            page.wait_for_timeout(1000)
            page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
            size_kb = _safe_file_size(pdf_path) // 1024
            log.info("  [OK] day%d.pdf (%dKB)", day, size_kb)
            return pdf_path
        except Exception as exc:
            log.warning("  [RETRY %d/%d] day%d: %s", attempt, PDF_RENDER_RETRIES, day, exc)
            if attempt == PDF_RENDER_RETRIES:
                log.error("  [FAIL] day%d gave up after %d attempts", day, PDF_RENDER_RETRIES)
        finally:
            if page is not None:
                try:
                    page.close()
                except Exception:
                    pass
    return None


def _build_cover_pdf(cover_path: Path, pdf_dir: Path) -> Path | None:
    """Convert cover.png to a single-page PDF. Returns the PDF path or None."""
    if not cover_path.exists():
        log.info("  Cover image not found at %s – skipping", cover_path)
        return None
    from PIL import Image
    cover_pdf = pdf_dir / "_cover.pdf"
    img = None
    try:
        img = Image.open(cover_path)
        img.save(str(cover_pdf), "PDF", resolution=150)
        log.info("  Added cover (no page number)")
        return cover_pdf
    except Exception as exc:
        log.error("Cover PDF conversion failed: %s", exc)
        _cleanup_temp_files(cover_pdf)
        return None
    finally:
        if img is not None:
            img.close()


def _build_toc_pdf(toc_path: Path, qrcode_path: Path, pdf_dir: Path) -> Path | None:
    """Build TOC PDF (with optional QR code overlay). Returns the PDF path or None."""
    if not toc_path.exists():
        log.info("  TOC image not found at %s – skipping", toc_path)
        return None
    from PIL import Image, ImageDraw, ImageFont

    toc_pdf = pdf_dir / "_toc.pdf"
    img = None
    try:
        img = Image.open(toc_path).convert("RGBA")

        # QR code overlay
        if qrcode_path.exists():
            qr = None
            try:
                qr = Image.open(qrcode_path).convert("RGBA")
                qr_size = int(img.width * 0.08)
                qr = qr.resize((qr_size, qr_size), Image.LANCZOS)
                x = img.width - qr_size - int(img.width * 0.05)
                y = int(img.height * 0.04)
                pad = 6
                draw = ImageDraw.Draw(img)
                draw.rectangle(
                    [x - pad, y - pad, x + qr_size + pad, y + qr_size + pad],
                    fill=(255, 255, 255, 255),
                )
                img.paste(qr, (x, y), qr)
                try:
                    font = ImageFont.truetype("msyh.ttc", max(10, qr_size // 6))
                except Exception:
                    font = ImageFont.load_default()
                text = "扫码听音频"
                bbox = draw.textbbox((0, 0), text, font=font)
                tw = bbox[2] - bbox[0]
                tx = x + (qr_size - tw) // 2
                ty = y + qr_size + pad + 2
                draw.text((tx, ty), text, fill=(100, 100, 100, 255), font=font)
                log.info("  QR code overlaid on TOC")
            finally:
                if qr is not None:
                    qr.close()

        img.save(str(toc_pdf), "PDF", resolution=150)
        log.info("  Added TOC (no page number)")
        return toc_pdf
    except Exception as exc:
        log.error("TOC PDF conversion failed: %s", exc)
        _cleanup_temp_files(toc_pdf)
        return None
    finally:
        if img is not None:
            img.close()


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def render_all(student: str, start_day: int = 1, end_day: int = TOTAL_DAYS):
    """Synchronous main pipeline: HTML → PDF → merge → page numbers."""
    from playwright.sync_api import sync_playwright
    from PyPDF2 import PdfMerger

    # ── Validate inputs ──
    if start_day < 1 or end_day > TOTAL_DAYS or start_day > end_day:
        log.error("Invalid day range: %d–%d (must be 1–%d)", start_day, end_day, TOTAL_DAYS)
        return

    paths = _validate_student(student)
    cache_dir = Path(paths["cache_dir"])
    output_dir = Path(paths["output_dir"])
    covers_dir = Path(paths["covers_dir"])
    html_dir = output_dir / "html"
    pdf_dir = output_dir / "pdf"
    images_dir = output_dir / "images"

    for d in (html_dir, pdf_dir):
        d.mkdir(parents=True, exist_ok=True)

    env = Environment(loader=FileSystemLoader("templates"))

    start_time = time.time()
    failed_days: list[int] = []
    temp_files: list[Path] = []  # track for cleanup

    # ── Step 1: Regenerate HTML ──
    step1_start = time.time()
    log.info("=== Step 1: Regenerating HTML (days %d–%d) ===", start_day, end_day)
    for day in range(start_day, end_day + 1):
        ok = regenerate_html(day, cache_dir, html_dir, images_dir, output_dir, env)
        if not ok:
            failed_days.append(day)
    log.info("Step 1 done in %.1fs", time.time() - step1_start)

    # ── Step 2: Render PDFs ──
    step2_start = time.time()
    log.info("=== Step 2: Rendering PDFs ===")
    rendered: list[Path] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for day in range(start_day, end_day + 1):
                    result = _render_single_pdf(browser, day, html_dir, pdf_dir)
                    if result is not None:
                        rendered.append(result)
                    elif day not in failed_days:
                        failed_days.append(day)
            finally:
                browser.close()
    except Exception as exc:
        log.error("Playwright fatal error: %s", exc)

    log.info("Step 2 done in %.1fs (%d/%d PDFs rendered)",
             time.time() - step2_start, len(rendered), end_day - start_day + 1)

    if not rendered:
        log.error("No PDFs rendered – aborting merge")
        _cleanup_temp_files(*temp_files)
        return

    # ── Step 3: Merge into temp file ──
    step3_start = time.time()
    log.info("=== Step 3: Merging %d PDFs ===", len(rendered))

    cover_pdf = _build_cover_pdf(covers_dir / "cover.png", pdf_dir)
    toc_pdf = _build_toc_pdf(
        covers_dir / "toc.png",
        output_dir / "qrcode" / "textbook_audio.png",
        pdf_dir,
    )

    skip_count = 0
    merger = None
    temp_merged = pdf_dir / "_merged_temp.pdf"

    try:
        merger = PdfMerger()
        if cover_pdf is not None:
            merger.append(str(cover_pdf))
            skip_count += 1
            temp_files.append(cover_pdf)
        if toc_pdf is not None:
            merger.append(str(toc_pdf))
            skip_count += 1
            temp_files.append(toc_pdf)

        for pdf_path in sorted(rendered, key=lambda p: int(p.stem.replace("day", ""))):
            merger.append(str(pdf_path))

        merger.write(str(temp_merged))
        log.info("  Temp merged: %s", temp_merged)
    except Exception as exc:
        log.error("PDF merge failed: %s", exc)
        _cleanup_temp_files(*temp_files)
        return
    finally:
        if merger is not None:
            merger.close()

    log.info("Step 3 done in %.1fs", time.time() - step3_start)

    # ── Step 4: Add page numbers ──
    step4_start = time.time()
    log.info("=== Step 4: Adding page numbers (skip first %d pages) ===", skip_count)
    final_path = output_dir / "complete_textbook.pdf"

    try:
        numbered = add_page_numbers(temp_merged, final_path, skip_count)
    except Exception as exc:
        log.error("Page numbering failed: %s", exc)
        log.error("Merged temp file preserved at: %s", temp_merged)
        return

    # Clean up temp files only after everything succeeded
    _cleanup_temp_files(temp_merged, *temp_files)

    log.info("Step 4 done in %.1fs", time.time() - step4_start)

    # ── Summary ──
    total_time = time.time() - start_time
    try:
        size_mb = final_path.stat().st_size / (1024 * 1024)
    except OSError:
        size_mb = 0

    log.info("=" * 50)
    log.info("DONE")
    log.info("  File: %s", final_path)
    log.info("  Pages: %d unnumbered + %d numbered = %d total",
             skip_count, numbered, skip_count + numbered)
    log.info("  Size: %.1fMB", size_mb)
    log.info("  Time: %.1fs", total_time)

    if failed_days:
        log.warning("FAILED DAYS: %s (check logs above for details)",
                     ", ".join(str(d) for d in failed_days))
    else:
        log.info("All %d days rendered successfully ✓", end_day - start_day + 1)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _parse_args():
    parser = argparse.ArgumentParser(
        description="Render 21-day oral English textbook PDF from cached JSON data."
    )
    parser.add_argument("--student", "-S", default="hoz",
                        help="Student name (default: hoz)")
    parser.add_argument("--start", "-s", type=int, default=1,
                        help="Start day number (default: 1)")
    parser.add_argument("--end", "-e", type=int, default=TOTAL_DAYS,
                        help=f"End day number (default: {TOTAL_DAYS})")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    render_all(args.student, args.start, args.end)
