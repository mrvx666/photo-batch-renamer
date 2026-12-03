from pathlib import Path

from photo_batch_renamer.models.enums import SaveMode
from photo_batch_renamer.models.task_item import PhotoTaskItem
from photo_batch_renamer.services.file_planner import PlanIssueCode, build_operation_plan


def test_plan_lists_empty_cards_and_operations(tmp_path: Path) -> None:
    source = tmp_path / "IMG.JPG"
    source.write_bytes(b"photo")
    plan = build_operation_plan(
        [PhotoTaskItem(1, source), PhotoTaskItem(2)], "工程 ZK", SaveMode.COPY, tmp_path / "out"
    )
    assert plan.empty_numbers == (2,)
    assert len(plan.items) == 1
    assert plan.items[0].target == tmp_path / "out" / "工程 ZK1.JPG"
    assert plan.items[0].size == 5


def test_plan_detects_missing_source_before_execution(tmp_path: Path) -> None:
    plan = build_operation_plan([PhotoTaskItem(1, tmp_path / "gone.jpg")], "ZK", SaveMode.COPY, tmp_path)
    assert PlanIssueCode.MISSING_SOURCE in {issue.code for issue in plan.issues}
    assert not plan.is_ready


def test_plan_detects_external_conflict_but_keeps_it_confirmable(tmp_path: Path) -> None:
    source = tmp_path / "old.jpg"
    source.write_bytes(b"source")
    target = tmp_path / "ZK1.jpg"
    target.write_bytes(b"existing")
    plan = build_operation_plan([PhotoTaskItem(1, source)], "ZK", SaveMode.COPY, tmp_path)
    assert plan.conflicts == (target,)
    assert plan.is_ready


def test_in_place_cycle_is_not_reported_as_external_conflict(tmp_path: Path) -> None:
    first = tmp_path / "A.jpg"
    second = tmp_path / "B.jpg"
    first.write_bytes(b"A")
    second.write_bytes(b"B")
    plan = build_operation_plan(
        [PhotoTaskItem(1, first), PhotoTaskItem(2, second)],
        "",
        SaveMode.RENAME_IN_PLACE,
        None,
        target_names={1: "B.jpg", 2: "A.jpg"},
    )
    assert plan.conflicts == ()
    assert plan.is_ready


def test_plan_rejects_duplicate_windows_case_insensitive_targets(tmp_path: Path) -> None:
    first = tmp_path / "a.jpg"
    second = tmp_path / "b.jpg"
    first.write_bytes(b"a")
    second.write_bytes(b"b")
    plan = build_operation_plan(
        [PhotoTaskItem(1, first), PhotoTaskItem(2, second)],
        "ZK",
        SaveMode.RENAME_IN_PLACE,
        None,
        target_names={1: "Same.jpg", 2: "same.JPG"},
    )
    assert PlanIssueCode.DUPLICATE_TARGET in {issue.code for issue in plan.issues}


def test_plan_validates_a_manually_edited_target_filename(tmp_path: Path) -> None:
    source = tmp_path / "source.jpg"
    source.write_bytes(b"source")
    plan = build_operation_plan(
        [PhotoTaskItem(1, source)],
        "ZK",
        SaveMode.COPY,
        tmp_path / "out",
        target_names={1: "not-an-image.txt"},
    )
    assert PlanIssueCode.INVALID_NAME in {issue.code for issue in plan.issues}
