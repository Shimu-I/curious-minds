"""Settings. Everything is local; these are the only knobs for now."""
import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = REPO_ROOT / "frontend" / "dist"  # made by: make web


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    max_upload_mb: int = 50

    @property
    def db_path(self) -> Path:
        return self.data_dir / "database" / "twcm.db"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def papers_dir(self) -> Path:
        return self.data_dir / "papers"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def get_settings() -> Settings:
    """Read settings at call time so tests can point TWCM_DATA_DIR elsewhere."""
    return Settings(
        data_dir=Path(os.environ.get("TWCM_DATA_DIR", REPO_ROOT / "data")),
        max_upload_mb=int(os.environ.get("TWCM_MAX_UPLOAD_MB", "50")),
    )
