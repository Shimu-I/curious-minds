"""Settings. Everything is local; the only knob for now is where data lives."""
import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "database" / "twcm.db"


def get_settings() -> Settings:
    """Read settings at call time so tests can point TWCM_DATA_DIR elsewhere."""
    return Settings(data_dir=Path(os.environ.get("TWCM_DATA_DIR", REPO_ROOT / "data")))
