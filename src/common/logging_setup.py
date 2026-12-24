"""Console and file logging."""
from __future__ import annotations

import logging
import sys
from pathlib import Path


def get_logger(logs_dir: Path) -> logging.Logger:
    logger = logging.getLogger("novamart")
    target = str((logs_dir / "etl_pipeline.log").resolve())
    if any(getattr(h, "baseFilename", None) == target for h in logger.handlers):
        return logger
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s")
    for handler in (logging.StreamHandler(sys.stdout),
                    logging.FileHandler(target, encoding="utf-8")):
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    return logger
