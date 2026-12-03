import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging(app_data_dir: Path) -> logging.Logger:
    log_dir = app_data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("photo_batch_renamer")
    if not logger.handlers:
        handler = RotatingFileHandler(log_dir / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
