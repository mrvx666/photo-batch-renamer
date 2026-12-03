import logging
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from photo_batch_renamer.models.enums import SaveMode
from photo_batch_renamer.models.operation_plan import OperationItem, OperationPlan


class FileExecutionError(RuntimeError):
    """计划尚未获得执行条件时抛出。"""


@dataclass(slots=True)
class ExecutionResult:
    succeeded: int = 0
    failed: int = 0
    overwritten: int = 0
    errors: list[str] = field(default_factory=list)
    rollback_temp_paths: list[Path] = field(default_factory=list)


def _ensure_executable(plan: OperationPlan, allow_overwrite: bool) -> None:
    if not plan.is_ready:
        raise FileExecutionError("操作计划尚未通过基础校验。")
    if plan.conflicts and not allow_overwrite:
        raise FileExecutionError("存在未确认的同名文件冲突。")


def _copy_or_move(plan: OperationPlan, allow_overwrite: bool, result: ExecutionResult, progress: Callable[[int, int, OperationItem], None] | None) -> ExecutionResult:
    for index, operation in enumerate(plan.items, 1):
        try:
            operation.target.parent.mkdir(parents=True, exist_ok=True)
            if operation.target.exists():
                if not allow_overwrite:
                    raise FileExecutionError(f"发现执行时新增的同名文件：{operation.target}")
                operation.target.unlink()
                result.overwritten += 1
            if operation.mode is SaveMode.COPY:
                shutil.copy2(operation.source, operation.target)
            else:
                shutil.move(str(operation.source), str(operation.target))
            result.succeeded += 1
        except Exception as error:  # Record per-file errors and continue as required.
            result.failed += 1
            message = f"{operation.source} -> {operation.target}: {error}"
            logging.getLogger("photo_batch_renamer").error(message)
            result.errors.append(message)
        if progress:
            progress(index, len(plan.items), operation)
    return result


def _temporary_path(source: Path) -> Path:
    return source.with_name(f".__photo_renamer_tmp__{uuid.uuid4().hex}{source.suffix}")


def _rename_in_place(plan: OperationPlan, allow_overwrite: bool, result: ExecutionResult, progress: Callable[[int, int, OperationItem], None] | None) -> ExecutionResult:
    staged: list[tuple[OperationItem, Path]] = []
    finalized: list[tuple[OperationItem, Path]] = []
    try:
        for operation in plan.items:
            temporary = _temporary_path(operation.source)
            operation.source.rename(temporary)
            staged.append((operation, temporary))
        for index, (operation, temporary) in enumerate(staged, 1):
            if operation.target.exists():
                if not allow_overwrite:
                    raise FileExecutionError(f"发现未确认的同名文件：{operation.target}")
                operation.target.unlink()
                result.overwritten += 1
            temporary.rename(operation.target)
            finalized.append((operation, temporary))
            if progress:
                progress(index, len(plan.items), operation)
        result.succeeded = len(plan.items)
    except Exception as error:
        result.failed = len(plan.items)
        result.errors.append(str(error))
        for operation, _ in reversed(finalized):
            try:
                if operation.target.exists():
                    operation.target.rename(operation.source)
            except Exception:
                result.rollback_temp_paths.append(operation.target)
        for operation, temporary in reversed(staged):
            try:
                if temporary.exists():
                    temporary.rename(operation.source)
            except Exception:
                result.rollback_temp_paths.append(temporary)
        logging.getLogger("photo_batch_renamer").exception("原目录重命名失败并已尝试回滚：%s", error)
    return result


def execute_plan(
    plan: OperationPlan,
    allow_overwrite: bool,
    progress_callback: Callable[[int, int, OperationItem], None] | None = None,
) -> ExecutionResult:
    _ensure_executable(plan, allow_overwrite)
    result = ExecutionResult()
    if plan.items[0].mode is SaveMode.RENAME_IN_PLACE:
        return _rename_in_place(plan, allow_overwrite, result, progress_callback)
    return _copy_or_move(plan, allow_overwrite, result, progress_callback)
