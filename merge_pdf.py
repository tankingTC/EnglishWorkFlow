"""
PDF合并脚本
直接从HTML文件生成合并的PDF（跳过单独PDF生成）
"""

import os
import re
import argparse
from pathlib import Path
from typing import List, Optional


def extract_body_content(html_content: str) -> str:
    """从HTML中提取body内容"""
    body_match = re.search(r'<body[^>]*>(.*?)</body>', html_content, re.DOTALL | re.IGNORECASE)
    if body_match:
        return body_match.group(1)

    head_match = re.search(r'</head>', html_content, re.IGNORECASE)
    if head_match:
        return html_content[head_match.end():]

    return html_content


def merge_html_files_to_single_html(
    html_files: List[Path],
    cover_html: Optional[str] = None,
    toc_html: Optional[str] = None
) -> str:
    """将多个HTML文件合并为单个HTML"""
    first_html = html_files[0].read_text(encoding='utf-8') if html_files else ""

    head_match = re.search(r'<head[^>]*>(.*?)</head>', first_html, re.DOTALL | re.IGNORECASE)
    head_content = head_match.group(1) if head_match else ""

    merged_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>完整教材 - 21天个性化口语</title>
    {head_content}
    <style>
        @page {{
            size: A4;
            margin: 0;
        }}

        body {{
            margin: 0;
            padding: 0;
            background: none;
        }}

        .day-section {{
            page-break-after: always;
            page-break-inside: avoid;
        }}

        .day-section:last-child {{
            page-break-after: auto;
        }}

        #cover, #toc {{
            display: flex;
            justify-content: center;
            align-items: center;
            height: 297mm;
            overflow: hidden;
        }}

        .a4-page {{
            margin: 0;
            box-shadow: none;
        }}
    </style>
</head>
<body>
"""

    if cover_html:
        merged_html += f'<div class="day-section" id="cover">{cover_html}</div>\n'

    if toc_html:
        merged_html += f'<div class="day-section" id="toc">{toc_html}</div>\n'

    for i, html_file in enumerate(html_files, 1):
        print(f"  合并: {html_file.name}")
        content = html_file.read_text(encoding='utf-8')
        body_content = extract_body_content(content)

        body_content = re.sub(
            r'src=["\'](\.\./)*output/',
            f'src="file:///{os.path.abspath("output").replace(chr(92), "/")}/',
            body_content
        )

        merged_html += f'<div class="day-section" id="day{i}">\n{body_content}\n</div>\n'

    merged_html += """
</body>
</html>
"""

    return merged_html


async def merge_html_to_pdf(
    html_dir: str,
    output_path: str,
    start_day: int = 1,
    end_day: int = 21,
    cover_path: Optional[str] = None,
    toc_path: Optional[str] = None,
    qrcode_path: Optional[str] = None
) -> bool:
    """
    直接从HTML文件生成合并的PDF（跳过单独PDF生成）

    Args:
        html_dir: HTML文件目录
        output_path: 输出PDF文件路径
        start_day: 起始Day号
        end_day: 结束Day号
        cover_path: 封面图片路径（PNG/JPG，可选）
        toc_path: 目录图片路径（PNG/JPG，可选）
        qrcode_path: 二维码图片路径（可选，嵌入目录页）

    Returns:
        是否成功
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("错误: 需要安装 playwright 库")
        print("运行: pip install playwright && playwright install chromium")
        return False

    html_dir = Path(html_dir)

    html_files: List[Path] = []
    for day_num in range(start_day, end_day + 1):
        html_path = html_dir / f"day{day_num}.html"
        if html_path.exists():
            html_files.append(html_path)
        else:
            print(f"警告: 未找到 {html_path}")

    if not html_files:
        print("错误: 没有找到HTML文件")
        return False

    print(f"\n从HTML直接生成合并PDF...")
    print(f"  包含 {len(html_files)} 天的内容")

    cover_html = None
    toc_html = None

    if cover_path and os.path.exists(cover_path):
        print(f"  添加封面: {Path(cover_path).name}")
        abs_cover = os.path.abspath(cover_path).replace('\\', '/')
        cover_html = f'<img src="file:///{abs_cover}" style="max-height:297mm;width:auto;max-width:100%;display:block;margin:0 auto;">'

    if toc_path and os.path.exists(toc_path):
        print(f"  添加目录: {Path(toc_path).name}")
        abs_toc = os.path.abspath(toc_path).replace('\\', '/')
        # Check for QR code to embed
        qr_html = ""
        if qrcode_path and os.path.exists(qrcode_path):
            import base64
            abs_qr = os.path.abspath(qrcode_path).replace('\\', '/')
            qr_html = f'''
            <div style="position:absolute; top:20mm; right:20mm; text-align:center; border:1px solid #ddd; border-radius:6px; padding:6px 8px; background:#fff; box-shadow:0 1px 4px rgba(0,0,0,0.1);">
                <img src="file:///{abs_qr}" style="width:72px; height:72px;">
                <div style="font-size:10px; color:#555; margin-top:2px; font-weight:500;">扫码听音频</div>
            </div>'''
            print(f"  添加二维码: {Path(qrcode_path).name}")
        toc_html = f'''<div style="position:relative; width:210mm; height:297mm;">
            <img src="file:///{abs_toc}" style="max-height:297mm; width:auto; max-width:100%; display:block; margin:0 auto;">
            {qr_html}
        </div>'''

    try:
        print(f"\n合并HTML内容...")
        merged_html = merge_html_files_to_single_html(html_files, cover_html, toc_html)

        output = Path(output_path)
        temp_html = output.parent / "temp_merged.html"
        output.parent.mkdir(parents=True, exist_ok=True)

        with open(temp_html, "w", encoding="utf-8") as f:
            f.write(merged_html)

        print(f"  临时HTML: {temp_html}")

        print(f"\n使用Playwright生成PDF...")
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()

            abs_path = os.path.abspath(str(temp_html))
            await page.goto(f"file:///{abs_path.replace(chr(92), '/')}", wait_until="networkidle")
            await page.wait_for_timeout(3000)

            await page.pdf(
                path=str(output),
                format="A4",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"}
            )

            await browser.close()

        temp_html.unlink(missing_ok=True)

        print(f"\n生成完成: {output}")
        print(f"文件大小: {output.stat().st_size / 1024 / 1024:.2f} MB")

        return True

    except Exception as e:
        print(f"从HTML生成PDF失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="从HTML生成合并PDF",
        epilog="""
示例:
  python merge_pdf.py --start 1 --end 21
  python merge_pdf.py --html-dir output/html --output output/complete.pdf
        """
    )

    parser.add_argument("--html-dir", type=str, default="output/html",
                       help="HTML文件目录 (默认: output/html)")
    parser.add_argument("--output", "-o", type=str, default="output/complete_textbook.pdf",
                       help="输出文件路径")
    parser.add_argument("--start", "-s", type=int, default=1,
                       help="起始Day号 (默认: 1)")
    parser.add_argument("--end", "-e", type=int, default=21,
                       help="结束Day号 (默认: 21)")
    parser.add_argument("--cover", type=str, help="封面图片路径")
    parser.add_argument("--toc", type=str, help="目录图片路径")

    args = parser.parse_args()

    import asyncio
    asyncio.run(merge_html_to_pdf(args.html_dir, args.output, args.start, args.end, args.cover, args.toc))


if __name__ == "__main__":
    main()