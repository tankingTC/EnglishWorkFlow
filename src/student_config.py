"""
学员配置模块
统一管理学员路径映射，避免多文件重复定义
"""

# 学员简称 -> 输入目录映射
STUDENT_INPUT_MAP = {
    "zhf": "示例/郑豪风定制材料/教材文本",
    "akang": "示例/阿康/教材文本",
    "hoz": "示例/Hoz",
}


def get_student_paths(student_name: str) -> dict:
    """
    根据学员名称获取所有路径

    Args:
        student_name: 学员简称（zhf/akang/...）

    Returns:
        {"input_dir", "output_dir", "cache_dir", "covers_dir"}
    """
    if student_name in STUDENT_INPUT_MAP:
        input_dir = STUDENT_INPUT_MAP[student_name]
    else:
        input_dir = f"示例/{student_name}/教材文本"
    return {
        "input_dir": input_dir,
        "output_dir": f"output/{student_name}",
        "cache_dir": f".cache/{student_name}",
        "covers_dir": f"covers/{student_name}",
    }
