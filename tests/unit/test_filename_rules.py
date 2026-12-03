from pathlib import Path

import pytest

from photo_batch_renamer.utils.filename_rules import (
    FilenameRuleError,
    SUPPORTED_SUFFIXES,
    build_target_name,
    is_supported_image,
    parse_number_range,
    validate_fixed_text,
)


def test_parse_number_range_includes_both_bounds() -> None:
    assert parse_number_range(5, 7) == [5, 6, 7]


@pytest.mark.parametrize("start,end", [(0, 1), (2, 1), ("1", 2), (1, "2")])
def test_parse_number_range_rejects_non_positive_or_non_integer_values(
    start: object, end: object
) -> None:
    with pytest.raises(FilenameRuleError):
        parse_number_range(start, end)


def test_parse_number_range_rejects_more_than_one_thousand_cards() -> None:
    with pytest.raises(FilenameRuleError, match="1000"):
        parse_number_range(1, 1001)


def test_validate_fixed_text_trims_outer_whitespace() -> None:
    assert validate_fixed_text("  xxx工程项目 ZK  ") == "xxx工程项目 ZK"


@pytest.mark.parametrize("text", ["", "  ", "ZK/1", "ZK:1", "ZK*1", "ZK?1", 'ZK"1', "ZK<1", "ZK>1", "ZK|1"])
def test_validate_fixed_text_rejects_empty_and_windows_illegal_characters(text: str) -> None:
    with pytest.raises(FilenameRuleError):
        validate_fixed_text(text)


def test_build_target_name_preserves_source_suffix_case() -> None:
    assert build_target_name("xxx工程项目 ZK", 12, ".JPG") == "xxx工程项目 ZK12.JPG"
    assert build_target_name("xxx工程项目 ZK", 12, ".png") == "xxx工程项目 ZK12.png"


def test_supported_formats_are_exactly_jpg_jpeg_and_png() -> None:
    assert SUPPORTED_SUFFIXES == frozenset({".jpg", ".jpeg", ".png"})
    assert is_supported_image(Path("A.JPG"))
    assert is_supported_image(Path("B.JPEG"))
    assert is_supported_image(Path("C.png"))
    assert not is_supported_image(Path("D.gif"))
