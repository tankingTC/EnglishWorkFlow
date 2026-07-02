"""
自动排版算法模块
根据内容量计算最优字号和排版配置
"""

from typing import Dict, Tuple, List
from dataclasses import dataclass
import math


@dataclass
class LayoutConfig:
    """排版配置"""
    base_font_size: int = 15
    min_font_size: int = 13
    max_font_size: int = 22
    line_height: float = 1.8
    card_padding: int = 10
    card_margin: int = 8
    section_margin: int = 14
    vocab_columns: int = 5
    section_title_size: int = 16

    def to_dict(self) -> dict:
        return {
            "base_font_size": self.base_font_size,
            "min_font_size": self.min_font_size,
            "max_font_size": self.max_font_size,
            "line_height": self.line_height,
            "card_padding": self.card_padding,
            "card_margin": self.card_margin,
            "section_margin": self.section_margin,
            "vocab_columns": self.vocab_columns,
            "section_title_size": self.section_title_size
        }


class _FontCalculator:
    """字号计算器（内部使用）"""

    CONTENT_WIDTH = 170  # mm (210 - 20*2)
    CONTENT_AREA = 170 * 259  # mm² (170 * 259)

    @staticmethod
    def calculate_optimal_font_size(
        content_items: List[dict],
        page_type: str,
        target_fill_ratio: float = 0.85
    ) -> LayoutConfig:
        """为页面计算最优字号"""
        total_chars = 0

        if page_type == "objectives":
            for item in content_items:
                total_chars += len(item.get("objective", ""))
                total_chars += len(item.get("activity", ""))

        elif page_type == "vocab":
            for item in content_items:
                total_chars += len(item.get("word", "")) + len(item.get("meaning", ""))

        elif page_type == "expressions":
            if isinstance(content_items, dict):
                for item in content_items.get("layer1", []):
                    total_chars += len(item.get("structure", "")) + len(item.get("structure_zh", ""))
                    for example in item.get("examples", []):
                        total_chars += len(example.get("sentence", "")) + len(example.get("translation", ""))
                for item in content_items.get("layer2", []):
                    total_chars += len(item.get("structure", "")) + len(item.get("structure_zh", ""))
                    if item.get("context"):
                        total_chars += len(item["context"].get("sentence", "")) + len(item["context"].get("translation", ""))
                    for answer in item.get("answers", []):
                        total_chars += len(answer.get("sentence", "")) + len(answer.get("translation", ""))
                    for ex in item.get("extra_examples", []):
                        total_chars += len(ex.get("sentence", "")) + len(ex.get("translation", ""))
            else:
                for item in content_items:
                    total_chars += len(item.get("sentence", "")) + len(item.get("translation", ""))

        elif page_type == "reading":
            for item in content_items:
                total_chars += len(item)

        elif page_type == "roleplay":
            for item in content_items:
                total_chars += len(item)

        elif page_type == "test":
            for item in content_items:
                total_chars += len(item.get("content", ""))

        if total_chars == 0:
            return LayoutConfig()

        target_area = _FontCalculator.CONTENT_AREA * target_fill_ratio
        coefficient = 0.12
        optimal_font_size = math.sqrt(target_area / (total_chars * coefficient))
        optimal_font_size_px = int(optimal_font_size / 0.35)

        config = LayoutConfig()
        config.base_font_size = max(config.min_font_size, min(config.max_font_size, optimal_font_size_px))

        # 内容少时用更大行距和间距填充页面
        if config.base_font_size >= 20:
            config.line_height = 2.2
            config.card_padding = 18
            config.card_margin = 14
            config.section_margin = 18
        elif config.base_font_size >= 16:
            config.line_height = 2.0
            config.card_padding = 14
            config.card_margin = 10
            config.section_margin = 14
        else:
            config.line_height = 1.8
            config.card_padding = max(10, int(config.base_font_size * 0.8))
            config.card_margin = max(8, int(config.base_font_size * 0.5))

        if page_type == "vocab":
            vocab_count = len(content_items)
            if vocab_count <= 5:
                config.vocab_columns = vocab_count
            elif vocab_count <= 8:
                config.vocab_columns = 4
            elif vocab_count <= 12:
                config.vocab_columns = 5
            else:
                config.vocab_columns = 6

        return config


def calculate_layout(data: dict) -> Tuple[Dict[str, LayoutConfig], str, LayoutConfig]:
    """
    计算排版配置的主函数

    Args:
        data: 解析后的数据

    Returns:
        (配置字典, CSS变量字符串, 主配置)
    """
    fc = _FontCalculator
    configs = {}

    # 教学目标页 (包含目标 + 时间轴)
    objectives_page_data = data.get("objectives", []) + data.get("timelines", [])
    configs["objectives"] = fc.calculate_optimal_font_size(objectives_page_data, "objectives")

    # 词汇页
    vocab_data = data.get("vocabularies", []) + data.get("extended_vocabularies", [])
    configs["vocab"] = fc.calculate_optimal_font_size(vocab_data, "vocab")

    # 口语表达页
    configs["expressions"] = fc.calculate_optimal_font_size(data.get("expressions", []), "expressions")

    # 阅读页 (阅读 + 听力)
    reading_data = [data.get("reading_material", ""), data.get("listening_material", "")]
    configs["reading"] = fc.calculate_optimal_font_size(reading_data, "reading")

    # 角色扮演页 (角色扮演 + 演讲)
    roleplay_data = [data.get("roleplay_scenario", ""), data.get("speech_framework", "")]
    configs["roleplay"] = fc.calculate_optimal_font_size(roleplay_data, "roleplay")

    # 测试页
    test_data = [{"content": data.get("daily_test", "")}]
    configs["test"] = fc.calculate_optimal_font_size(test_data, "test")

    # 生成CSS变量
    css_vars = []
    main_config = configs.get("objectives", LayoutConfig())
    css_vars.append(f"--base-font-size: {main_config.base_font_size}px;")
    css_vars.append(f"--line-height: {main_config.line_height};")
    css_vars.append(f"--card-padding: {main_config.card_padding}px;")
    css_vars.append(f"--card-margin: {main_config.card_margin}px;")
    css_vars.append(f"--section-margin: {main_config.section_margin}px;")

    for page_type, config in configs.items():
        prefix = f"--{page_type}"
        css_vars.append(f"{prefix}-font-size: {config.base_font_size}px;")
        css_vars.append(f"{prefix}-line-height: {config.line_height};")
        css_vars.append(f"{prefix}-card-padding: {config.card_padding}px;")
        css_vars.append(f"{prefix}-card-margin: {config.card_margin}px;")
        if page_type == "vocab":
            css_vars.append(f"{prefix}-columns: {config.vocab_columns};")

    css_vars_str = "\n            ".join(css_vars)

    return configs, css_vars_str, main_config