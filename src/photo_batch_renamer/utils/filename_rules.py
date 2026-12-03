from pathlib import Path


SUPPORTED_SUFFIXES = frozenset({".jpg", ".jpeg", ".png"})
_ILLEGAL_FILENAME_CHARACTERS = frozenset('\\/:*?"<>|')
MAX_CARD_COUNT = 1000


class FilenameRuleError(ValueError):
    """用户输入的命名规则无效。"""


def is_supported_image(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def validate_fixed_text(text: str) -> str:
    normalized = text.strip()
    if not normalized:
        raise FilenameRuleError("请输入文件名固定部分。")
    if any(character in _ILLEGAL_FILENAME_CHARACTERS for character in normalized):
        raise FilenameRuleError("文件名固定部分包含 Windows 非法字符。")
    if Path(normalized).name != normalized:
        raise FilenameRuleError("文件名固定部分不能包含目录路径。")
    return normalized


def validate_target_name(name: str) -> str:
    """Validate a complete user-entered image filename, including its suffix."""
    normalized = name.strip()
    if not normalized:
        raise FilenameRuleError("请输入完整的保存文件名。")
    if any(character in _ILLEGAL_FILENAME_CHARACTERS for character in normalized):
        raise FilenameRuleError("保存文件名包含 Windows 非法字符。")
    if Path(normalized).name != normalized:
        raise FilenameRuleError("保存文件名不能包含文件夹路径。")
    if Path(normalized).suffix.lower() not in SUPPORTED_SUFFIXES:
        raise FilenameRuleError("保存文件名必须以 .jpg、.jpeg 或 .png 结尾。")
    return normalized


def parse_number_range(start: int, end: int) -> list[int]:
    if type(start) is not int or type(end) is not int or start <= 0 or end < start:
        raise FilenameRuleError("请输入有效的起始编号和结束编号。")
    if end - start + 1 > MAX_CARD_COUNT:
        raise FilenameRuleError(f"一次最多生成 {MAX_CARD_COUNT} 个方框。")
    return list(range(start, end + 1))


def build_target_name(fixed_text: str, number: int, suffix: str) -> str:
    validated_text = validate_fixed_text(fixed_text)
    if type(number) is not int or number <= 0:
        raise FilenameRuleError("编号必须为正整数。")
    if suffix.lower() not in SUPPORTED_SUFFIXES:
        raise FilenameRuleError("不支持的图片格式。")
    return f"{validated_text}{number}{suffix}"
