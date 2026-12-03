from pathlib import Path

import pytest

from photo_batch_renamer.models.enums import SaveMode
from photo_batch_renamer.models.task_item import PhotoTaskItem
from photo_batch_renamer.services.file_executor import FileExecutionError, execute_plan
from photo_batch_renamer.services.file_planner import build_operation_plan


def test_copy_keeps_source_and_writes_target(tmp_path: Path) -> None:
    source = tmp_path / "raw.JPG"
    source.write_bytes(b"original")
    output = tmp_path / "out"
    output.mkdir()
    plan = build_operation_plan([PhotoTaskItem(1, source)], "ZK", SaveMode.COPY, output)
    result = execute_plan(plan, allow_overwrite=False)
    assert result.succeeded == 1
    assert source.read_bytes() == b"original"
    assert (tmp_path / "out" / "ZK1.JPG").read_bytes() == b"original"


def test_move_removes_source(tmp_path: Path) -> None:
    source = tmp_path / "raw.png"
    source.write_bytes(b"original")
    output = tmp_path / "out"
    output.mkdir()
    plan = build_operation_plan([PhotoTaskItem(1, source)], "ZK", SaveMode.MOVE, output)
    execute_plan(plan, allow_overwrite=False)
    assert not source.exists()
    assert (tmp_path / "out" / "ZK1.png").read_bytes() == b"original"


def test_conflict_requires_explicit_overwrite_confirmation(tmp_path: Path) -> None:
    source = tmp_path / "raw.jpg"
    source.write_bytes(b"new")
    (tmp_path / "ZK1.jpg").write_bytes(b"old")
    plan = build_operation_plan([PhotoTaskItem(1, source)], "ZK", SaveMode.COPY, tmp_path)
    with pytest.raises(FileExecutionError):
        execute_plan(plan, allow_overwrite=False)
    execute_plan(plan, allow_overwrite=True)
    assert (tmp_path / "ZK1.jpg").read_bytes() == b"new"


def test_in_place_swap_preserves_both_contents(tmp_path: Path) -> None:
    first = tmp_path / "A.jpg"
    second = tmp_path / "B.jpg"
    first.write_bytes(b"from-A")
    second.write_bytes(b"from-B")
    plan = build_operation_plan(
        [PhotoTaskItem(1, first), PhotoTaskItem(2, second)], "", SaveMode.RENAME_IN_PLACE, None,
        target_names={1: "B.jpg", 2: "A.jpg"},
    )
    result = execute_plan(plan, allow_overwrite=False)
    assert result.succeeded == 2
    assert first.read_bytes() == b"from-B"
    assert second.read_bytes() == b"from-A"
