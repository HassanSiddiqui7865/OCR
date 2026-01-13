"""Configuration and setup utilities"""
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def setup_poppler_path(project_root: Path) -> None:
    """Configure Poppler path - check project root first"""
    poppler_bin = project_root / "poppler" / "Library" / "bin"
    
    if poppler_bin.exists() and (poppler_bin / "pdftoppm.exe").exists():
        os.environ["PATH"] = str(poppler_bin) + os.pathsep + os.environ.get("PATH", "")
        logger.info(f"Using local Poppler from: {poppler_bin}")
    else:
        alt_path = project_root / "poppler" / "bin"
        if alt_path.exists() and (alt_path / "pdftoppm.exe").exists():
            os.environ["PATH"] = str(alt_path) + os.pathsep + os.environ.get("PATH", "")
            logger.info(f"Using local Poppler from: {alt_path}")
