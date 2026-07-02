"""
全面检查和修复所有Day的所有模块内容
确保每个模块都有完整的内容
"""

import json
import os
import argparse
from pathlib import Path


def check_day_content(day_num: int, cache_dir: str = ".cache") -> dict:
    """
    检查指定Day的所有模块内容

    Args:
        day_num: Day号
        cache_dir: 缓存目录

    Returns:
        检查结果
    """
    cache_path = Path(cache_dir) / f"day_{day_num}_parsed.json"

    if not cache_path.exists():
        return {"status": "missing", "issues": ["缓存文件不存在"]}

    with open(cache_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    issues = []
    warnings = []

    # Module 1: 教学目标
    objectives = data.get('objectives', [])
    if not objectives:
        issues.append("Module 1: 缺少教学目标")
    elif len(objectives) < 2:
        warnings.append(f"Module 1: 教学目标较少 ({len(objectives)}个)")

    # Module 2: 时间轴
    timelines = data.get('timelines', [])
    if not timelines:
        warnings.append("Module 2: 缺少时间轴")

    # Module 3: 核心词汇
    vocabularies = data.get('vocabularies', [])
    if not vocabularies:
        issues.append("Module 3: 缺少核心词汇")
    elif len(vocabularies) < 8:
        warnings.append(f"Module 3: 词汇较少 ({len(vocabularies)}个)")

    # Module 4: 延展词汇
    extended_vocab = data.get('extended_vocabularies', [])
    if not extended_vocab:
        warnings.append("Module 4: 缺少延展词汇")
    elif len(extended_vocab) < 8:
        warnings.append(f"Module 4: 延展词汇较少 ({len(extended_vocab)}个)")

    # Module 5: 口语表达
    expressions = data.get('expressions', {})
    layer1 = expressions.get('layer1', []) if isinstance(expressions, dict) else []
    layer2 = expressions.get('layer2', []) if isinstance(expressions, dict) else []

    if not layer1 and not layer2:
        issues.append("Module 5: 缺少口语表达（Layer 1和Layer 2都为空）")
    else:
        # 检查额外例子
        for i, item in enumerate(layer2, 1):
            extra_examples = item.get('extra_examples', [])
            if len(extra_examples) < 3:
                warnings.append(f"Module 5: 问句{i}额外例子较少 ({len(extra_examples)}个)")

    # Module 6: 阅读材料
    reading = data.get('reading_material', '')
    if not reading:
        issues.append("Module 6: 缺少阅读材料")
    elif len(reading) < 200:
        warnings.append(f"Module 6: 阅读材料较短 ({len(reading)}字符)")

    # Module 7: 听力材料
    listening = data.get('listening_material', '')
    if not listening:
        issues.append("Module 7: 缺少听力材料")
    elif len(listening) < 200:
        warnings.append(f"Module 7: 听力材料较短 ({len(listening)}字符)")

    # Module 8: 角色扮演
    roleplay = data.get('roleplay_scenario', '')
    if not roleplay:
        warnings.append("Module 8: 缺少角色扮演")
    elif len(roleplay) < 100:
        warnings.append(f"Module 8: 角色扮演较短 ({len(roleplay)}字符)")

    # Module 9: 演讲框架
    speech = data.get('speech_framework', '')
    if not speech:
        warnings.append("Module 9: 缺少演讲框架")
    elif len(speech) < 100:
        warnings.append(f"Module 9: 演讲框架较短 ({len(speech)}字符)")

    # Module 10: 每日自测
    test = data.get('daily_test', '')
    if not test:
        warnings.append("Module 10: 缺少每日自测")
    elif len(test) < 50:
        warnings.append(f"Module 10: 每日自测较短 ({len(test)}字符)")

    return {
        "status": "ok" if not issues else "error",
        "issues": issues,
        "warnings": warnings,
        "stats": {
            "objectives": len(objectives),
            "timelines": len(timelines),
            "vocabularies": len(vocabularies),
            "extended_vocabularies": len(extended_vocab),
            "layer1": len(layer1),
            "layer2": len(layer2),
            "reading_length": len(reading),
            "listening_length": len(listening),
            "roleplay_length": len(roleplay),
            "speech_length": len(speech),
            "test_length": len(test)
        }
    }


def validate_all_days(student=None):
    """验证所有Day的内容完整性"""
    # 根据学员确定缓存目录
    if student:
        cache_dir = f".cache/{student}"
    else:
        cache_dir = ".cache"

    print("=" * 70)
    if student:
        print(f"Day 内容完整性检查报告 - 学员: {student}")
    else:
        print("Day 内容完整性检查报告")
    print("=" * 70)
    print()

    total_days = 21
    ok_days = 0
    warning_days = 0
    error_days = 0

    all_issues = []
    all_warnings = []

    for day_num in range(1, total_days + 1):
        result = check_day_content(day_num, cache_dir)

        if result["status"] == "missing":
            status_icon = "[X]"
            error_days += 1
        elif result["status"] == "error":
            status_icon = "[!]"
            error_days += 1
            all_issues.extend([(day_num, issue) for issue in result["issues"]])
        elif result["warnings"]:
            status_icon = "[~]"
            warning_days += 1
            all_warnings.extend([(day_num, warn) for warn in result["warnings"]])
        else:
            status_icon = "[OK]"
            ok_days += 1

        stats = result["stats"]
        print(f"{status_icon} Day {day_num:2d}: "
              f"L1={stats['layer1']}, L2={stats['layer2']}, "
              f"Vocab={stats['vocabularies']}, Read={stats['reading_length']}, "
              f"Listen={stats['listening_length']}")

    print()
    print("=" * 70)
    print("统计结果")
    print("=" * 70)
    print(f"总计: {total_days} 个Day")
    print(f"[OK] 完整: {ok_days} 个")
    print(f"[~] 有警告: {warning_days} 个")
    print(f"[!] 有问题: {error_days} 个")
    print()

    if all_issues:
        print("=" * 70)
        print("问题列表")
        print("=" * 70)
        for day_num, issue in all_issues:
            print(f"Day {day_num}: {issue}")
        print()

    if all_warnings:
        print("=" * 70)
        print("警告列表")
        print("=" * 70)
        for day_num, warn in all_warnings:
            print(f"Day {day_num}: {warn}")
        print()

    return {
        "total": total_days,
        "ok": ok_days,
        "warnings": warning_days,
        "errors": error_days,
        "issues": all_issues,
        "warning_list": all_warnings,
        "student": student,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PEMA Content Validator")
    parser.add_argument("--student", "-S", type=str, default=None,
                        help="学员名称（zhf/akang/...），检查指定学员的缓存")
    args = parser.parse_args()
    validate_all_days(student=args.student)
