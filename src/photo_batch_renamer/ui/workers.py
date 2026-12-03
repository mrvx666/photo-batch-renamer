from PySide6.QtCore import QThread, Signal

from photo_batch_renamer.models.operation_plan import OperationItem, OperationPlan
from photo_batch_renamer.services.file_executor import ExecutionResult, execute_plan


class SaveWorker(QThread):
    progress = Signal(int, int, str)
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, plan: OperationPlan, allow_overwrite: bool, parent: object | None = None) -> None:
        super().__init__(parent)
        self.plan = plan
        self.allow_overwrite = allow_overwrite

    def run(self) -> None:
        try:
            def report(done: int, total: int, item: OperationItem) -> None:
                self.progress.emit(done, total, f"{item.source.name} → {item.target.name}")
            self.completed.emit(execute_plan(self.plan, self.allow_overwrite, report))
        except Exception as error:
            self.failed.emit(str(error))
