from enum import StrEnum
from pathlib import Path

from photo_batch_renamer.models.enums import SaveMode
from photo_batch_renamer.models.operation_plan import OperationItem, OperationPlan, PlanIssue
from photo_batch_renamer.models.task_item import PhotoTaskItem
from photo_batch_renamer.utils.filename_rules import FilenameRuleError, build_target_name, is_supported_image, validate_target_name


class PlanIssueCode(StrEnum):
    MISSING_SOURCE = "missing_source"
    INVALID_DESTINATION = "invalid_destination"
    DUPLICATE_TARGET = "duplicate_target"
    SAME_PATH = "same_path"
    INVALID_NAME = "invalid_name"
    UNSUPPORTED_SOURCE = "unsupported_source"


def _windows_key(path: Path) -> str:
    return str(path.resolve(strict=False)).casefold()


def build_operation_plan(
    task_items: list[PhotoTaskItem],
    fixed_text: str,
    mode: SaveMode,
    destination: Path | None,
    *,
    target_names: dict[int, str] | None = None,
) -> OperationPlan:
    issues: list[PlanIssue] = []
    empty_numbers = tuple(item.number for item in task_items if item.source_path is None)
    if mode is not SaveMode.RENAME_IN_PLACE and (destination is None or not destination.parent.is_dir()):
        issues.append(PlanIssue(PlanIssueCode.INVALID_DESTINATION, "请选择有效的目标文件夹。", destination))

    operations: list[OperationItem] = []
    for item in task_items:
        source = item.source_path
        if source is None:
            continue
        source = Path(source)
        if not source.is_file():
            issues.append(PlanIssue(PlanIssueCode.MISSING_SOURCE, "原始文件不存在或已被移动。", source))
            continue
        if not is_supported_image(source):
            issues.append(PlanIssue(PlanIssueCode.UNSUPPORTED_SOURCE, "不支持的图片格式。", source))
            continue
        try:
            manual_name = (target_names or {}).get(item.number)
            name = validate_target_name(manual_name) if manual_name else build_target_name(fixed_text, item.number, source.suffix)
        except FilenameRuleError as error:
            issues.append(PlanIssue(PlanIssueCode.INVALID_NAME, str(error), source))
            continue
        target = source.parent / name if mode is SaveMode.RENAME_IN_PLACE else Path(destination) / name
        operations.append(OperationItem(item.number, source, target, mode, source.stat().st_size))

    target_keys: set[str] = set()
    for operation in operations:
        key = _windows_key(operation.target)
        if key in target_keys:
            issues.append(PlanIssue(PlanIssueCode.DUPLICATE_TARGET, "存在重复的目标文件名。", operation.target))
        target_keys.add(key)

    source_keys = {_windows_key(operation.source) for operation in operations}
    conflicts: list[Path] = []
    for operation in operations:
        target_key = _windows_key(operation.target)
        source_key = _windows_key(operation.source)
        if operation.mode is not SaveMode.RENAME_IN_PLACE and target_key == source_key:
            issues.append(PlanIssue(PlanIssueCode.SAME_PATH, "源文件与目标文件不能是同一实际路径。", operation.source))
        if operation.target.exists() and target_key not in source_keys:
            conflicts.append(operation.target)
    return OperationPlan(tuple(operations), empty_numbers, tuple(issues), tuple(dict.fromkeys(conflicts)))
