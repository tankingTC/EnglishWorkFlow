"""
目录页生成模块
为学员定制生成目录页（toc.png）
封面由学员自行准备，本模块仅负责目录生成

支持: 白底正式风格 + 音频二维码 + 页码
"""

import os
import sys
import argparse
from pathlib import Path
from typing import Optional

try:
    from PIL import Image, ImageDraw, ImageFont
    from dotenv import load_dotenv
    load_dotenv()
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# ── 配置 ────────────────────────────────────────────────
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920  # 9:16

# 颜色
COLOR_WHITE = (255, 255, 255)
COLOR_ACCENT = (108, 99, 255)       # #6C63FF
COLOR_LIGHT_GRAY = (200, 200, 210)

# 字体路径（Windows）
FONT_CHINESE = "C:/Windows/Fonts/msyh.ttc"
FONT_CHINESE_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_ENGLISH = "C:/Windows/Fonts/arial.ttf"
FONT_ENGLISH_BOLD = "C:/Windows/Fonts/arialbd.ttf"


def get_font(path: str, size: int):
    """安全加载字体"""
    try:
        if path.endswith(".ttc"):
            return ImageFont.truetype(path, size, index=0)
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()



def draw_centered_text(draw, text, y, width, font, fill=(255, 255, 255, 255), shadow=True):
    """绘制居中文字（带阴影）"""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (width - tw) // 2
    if shadow:
        draw.text((x + 2, y + 2), text, font=font, fill=(0, 0, 0, 80))
    draw.text((x, y), text, font=font, fill=fill)



def _parse_title(title_str: str):
    """
    从标题中拆分出英文和中文部分
    支持格式:
      - 'Day N: English Title (中文标题)'
      - 'English Title\n中文标题' (换行分隔)
    Returns: (english_title, chinese_title)
    """
    import re
    # 去掉开头的 "Day N: "
    cleaned = re.sub(r'^Day\s*\d+\s*[:：]\s*', '', title_str.strip())
    # 尝试匹配 "English (中文)" 括号模式
    m = re.match(r'^(.+?)\s*[（(]\s*(.+?)\s*[)）]\s*$', cleaned)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    # 尝试匹配换行模式 "English\n中文"
    lines = cleaned.split('\n')
    if len(lines) >= 2:
        en = lines[0].strip()
        cn = lines[1].strip()
        if en and cn:
            return en, cn
    # 无括号无换行，整体作为英文
    return cleaned.strip(), ""


def _load_day_titles(cache_dir: str) -> list:
    """从缓存目录加载21天的标题"""
    titles = []
    cache_path = Path(cache_dir)
    for day in range(1, 22):
        p = cache_path / f"day_{day}_parsed.json"
        if p.exists():
            try:
                import json as _json
                d = _json.loads(p.read_text(encoding="utf-8"))
                title = d.get("title", f"Day {day}")
            except Exception:
                title = f"Day {day}"
        else:
            title = f"Day {day}"
        titles.append(title)
    return titles


def _draw_logo_icon(draw, cx, y, size=40):
    """绘制言值口语logo图标（竖条纹）"""
    bar_w = 6
    gap = 8
    bars = [size, int(size * 0.6), size, int(size * 0.6), size]
    total_w = len(bars) * bar_w + (len(bars) - 1) * gap
    start_x = cx - total_w // 2
    color = (108, 99, 255, 255)  # #6C63FF
    for i, h in enumerate(bars):
        x = start_x + i * (bar_w + gap)
        draw.rounded_rectangle(
            [x, y, x + bar_w, y + h],
            radius=3, fill=color,
        )
    return y + size + 12


def create_toc(
    name: str,
    job: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    output_path: str = "toc.png",
    cache_dir: Optional[str] = None,
    ai_bg_path: Optional[str] = None,
    api_key: Optional[str] = None,
    qrcode_path: Optional[str] = None,
) -> bool:
    """
    生成目录页 toc.png — 白底正式风格，底部含音频二维码

    Args:
        name: 学员姓名
        job: 职业/行业
        width: 图片宽度
        height: 图片高度
        output_path: 输出路径
        cache_dir: 缓存目录（用于读取每天的标题）
        ai_bg_path: 不使用（保留兼容）
        api_key: 不使用（保留兼容）
        qrcode_path: 音频二维码图片路径（可选）

    Returns:
        是否成功
    """
    if not PIL_AVAILABLE:
        print("错误: 需要安装 Pillow 库")
        return False

    # ── 1. 白色背景 ──
    bg = Image.new("RGB", (width, height), (250, 250, 252))
    canvas = bg.convert("RGBA")
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # ── 2. 加载21天标题 ──
    if cache_dir:
        raw_titles = _load_day_titles(cache_dir)
    else:
        raw_titles = [f"Day {d}" for d in range(1, 22)]

    day_titles = [_parse_title(t) for t in raw_titles]

    # ── 3. 顶部 Logo + 品牌 ──
    margin_left = 80
    margin_right = width - 80
    content_width = margin_right - margin_left

    logo_y = 70
    logo_cx = width // 2
    # 绘制竖条纹logo
    bottom_y = _draw_logo_icon(draw, logo_cx, logo_y, size=36)

    # 品牌名 "言值口语"
    font_brand = get_font(FONT_CHINESE_BOLD, 36)
    draw_centered_text(draw, "言值口语", bottom_y + 8, width, font_brand,
                       fill=(50, 50, 60, 255), shadow=False)
    bottom_y += 55

    # 副标题 "21天专业定制教材"
    font_sub = get_font(FONT_CHINESE, 24)
    draw_centered_text(draw, "21天专业定制教材", bottom_y, width, font_sub,
                       fill=(100, 100, 110, 255), shadow=False)
    bottom_y += 38

    # 学员名 "{name} 专用版教材"
    font_student = get_font(FONT_CHINESE, 20)
    draw_centered_text(draw, f"{name} 专用版教材", bottom_y, width, font_student,
                       fill=(140, 140, 150, 255), shadow=False)
    bottom_y += 40

    # 蓝色分割线
    line_y = bottom_y
    line_w = 400
    lx1 = (width - line_w) // 2
    draw.line([(lx1, line_y), (lx1 + line_w, line_y)],
              fill=(*COLOR_ACCENT, 200), width=2)
    bottom_y += 30

    # ── 4. 21天列表 ──
    row_height = 58
    row_pad_top = 6
    row_pad_bottom = 6
    badge_w = 90
    badge_h = 32
    badge_radius = 16

    # 颜色
    badge_bg = (55, 65, 120, 255)        # 深蓝标签
    badge_text = (255, 255, 255, 255)     # 白色文字
    title_en_color = (40, 40, 50, 255)    # 深色英文标题
    title_cn_color = (80, 80, 95, 255)     # 深灰中文（提高对比度）
    row_even = (235, 240, 252, 255)       # 浅蓝行背景
    row_odd = (250, 250, 252, 255)        # 白色行背景

    font_day_badge = get_font(FONT_ENGLISH_BOLD, 17)
    font_en_title = get_font(FONT_ENGLISH_BOLD, 18)
    font_cn_title = get_font(FONT_CHINESE, 15)
    font_page_num = get_font(FONT_CHINESE, 15)

    list_top = bottom_y
    for i in range(21):
        day_num = i + 1
        en_title, cn_title = day_titles[i]
        page_num = (day_num - 1) * 8 + 1  # 每天8页，从第1页开始

        row_y = list_top + i * row_height
        row_bg = row_even if i % 2 == 0 else row_odd

        # 行背景
        draw.rectangle(
            [margin_left - 20, row_y, margin_right + 20, row_y + row_height],
            fill=row_bg,
        )

        # Day 标签（圆角矩形）
        badge_x = margin_left
        badge_y = row_y + (row_height - badge_h) // 2
        draw.rounded_rectangle(
            [badge_x, badge_y, badge_x + badge_w, badge_y + badge_h],
            radius=badge_radius, fill=badge_bg,
        )
        # 标签文字 "Day N"
        badge_label = f"Day {day_num}"
        bb = draw.textbbox((0, 0), badge_label, font=font_day_badge)
        btw = bb[2] - bb[0]
        bth = bb[3] - bb[1]
        draw.text(
            (badge_x + (badge_w - btw) // 2, badge_y + (badge_h - bth) // 2 - 1),
            badge_label, font=font_day_badge, fill=badge_text,
        )

        # 英文标题
        title_x = badge_x + badge_w + 20
        title_y_en = row_y + row_pad_top + 2
        draw.text((title_x, title_y_en), en_title, font=font_en_title,
                  fill=title_en_color)

        # 中文副标题
        if cn_title:
            title_y_cn = title_y_en + 24
            draw.text((title_x, title_y_cn), cn_title, font=font_cn_title,
                      fill=title_cn_color)

        # 右侧页码（第X页）
        page_label = f"第{page_num}页"
        pb = draw.textbbox((0, 0), page_label, font=font_page_num)
        pw = pb[2] - pb[0]
        page_x = margin_right - pw + 15
        page_y = row_y + (row_height - (pb[3] - pb[1])) // 2 - 1
        draw.text((page_x, page_y), page_label, font=font_page_num,
                  fill=title_cn_color)

    # ── 5. 底部：二维码 + 品牌 ──
    footer_y = list_top + 21 * row_height + 30
    # 分割线
    draw.line([(margin_left, footer_y), (margin_right, footer_y)],
              fill=(200, 200, 210, 255), width=1)
    footer_y += 20

    # 二维码区域
    qr_size = 120
    qr_label_y = footer_y
    if qrcode_path and os.path.exists(qrcode_path):
        try:
            qr_img = Image.open(qrcode_path).convert("RGBA")
            qr_img = qr_img.resize((qr_size, qr_size), Image.LANCZOS)
            qr_x = (width - qr_size) // 2
            qr_y = footer_y
            canvas.paste(qr_img, (qr_x, qr_y), qr_img)
            footer_y += qr_size + 10

            # 二维码说明文字
            font_qr_hint = get_font(FONT_CHINESE, 14)
            draw_centered_text(draw, "扫码听课文音频", footer_y, width, font_qr_hint,
                               fill=(120, 120, 130, 220), shadow=False)
            footer_y += 28
        except Exception as e:
            print(f"  二维码加载失败: {e}")

    font_footer_cn = get_font(FONT_CHINESE, 16)
    footer_text = f"{name} 专用版教材 | 言值口语"
    draw_centered_text(draw, footer_text, footer_y, width, font_footer_cn,
                       fill=(150, 150, 160, 255), shadow=False)
    footer_y += 28

    font_footer_en = get_font(FONT_ENGLISH, 14)
    draw_centered_text(draw, "Language Creates Value", footer_y, width, font_footer_en,
                       fill=(170, 170, 180, 200), shadow=False)

    # ── 6. 合成保存 ──
    canvas = Image.alpha_composite(canvas, overlay)
    canvas = canvas.convert("RGB")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, "PNG", quality=95)
    print(f"  目录页已保存: {output_path}")
    return True


def generate_toc(
    name: str,
    job: str = "",
    output_dir: Optional[str] = None,
    cache_dir: Optional[str] = None,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    qrcode_path: Optional[str] = None,
) -> dict:
    """
    生成目录页

    Args:
        name: 学员姓名
        job: 职业/行业（暂未使用，保留参数兼容）
        output_dir: 输出目录（默认 covers/{name}/）
        cache_dir: 缓存目录（用于读取每天标题，可选）
        width: 图片宽度
        height: 图片高度
        qrcode_path: 音频二维码图片路径（可选）

    Returns:
        {"toc": bool, "toc_path": str}
    """
    if output_dir is None:
        output_dir = f"covers/{name}"

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    toc_path = str(Path(output_dir) / "toc.png")

    print(f"\n{'='*50}")
    print(f"为学员 [{name}] 生成目录页")
    print(f"  输出目录: {output_dir}")
    print(f"  尺寸: {width}x{height}")
    print(f"{'='*50}")

    # 生成目录页
    toc_ok = create_toc(
        name=name,
        job=job,
        width=width,
        height=height,
        output_path=toc_path,
        cache_dir=cache_dir,
        qrcode_path=qrcode_path,
    )

    result = {
        "toc": toc_ok,
        "toc_path": toc_path,
    }

    print(f"\n{'='*50}")
    print(f"完成!")
    print(f"  目录: {'[OK]' if toc_ok else '[FAIL]'} {toc_path}")
    print(f"{'='*50}\n")

    return result


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description="PEMA 目录页生成器 - 为学员定制目录页 toc.png",
        epilog="""
示例:
  python generate_cover.py --name 郑豪风 --cache-dir .cache/zhf
  python generate_cover.py --name 阿康 --cache-dir .cache/akang --qrcode qr.png
        """,
    )

    parser.add_argument("--name", "-n", type=str, required=True,
                        help="学员姓名（用于显示在目录页上）")
    parser.add_argument("--job", "-j", type=str, default="",
                        help="职业/行业（保留参数，暂未使用）")
    parser.add_argument("--output", "-o", type=str, default=None,
                        help="输出目录（默认: covers/{name}/）")
    parser.add_argument("--cache-dir", type=str, default=None,
                        help="缓存目录（用于读取每天标题，如: .cache/akang）")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH,
                        help=f"图片宽度（默认: {DEFAULT_WIDTH}）")
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT,
                        help=f"图片高度（默认: {DEFAULT_HEIGHT}）")
    parser.add_argument("--qrcode", "-q", type=str, default=None,
                        help="音频二维码图片路径（嵌入目录页底部）")

    args = parser.parse_args()

    result = generate_toc(
        name=args.name,
        job=args.job,
        output_dir=args.output,
        cache_dir=args.cache_dir,
        width=args.width,
        height=args.height,
        qrcode_path=args.qrcode,
    )

    sys.exit(0 if result["toc"] else 1)


if __name__ == "__main__":
    main()
