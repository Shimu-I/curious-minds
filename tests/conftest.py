import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture()
def data_dir(tmp_path, monkeypatch):
    """Point TWCM at a throwaway data folder so tests never touch real data."""
    monkeypatch.setenv("TWCM_DATA_DIR", str(tmp_path))
    return tmp_path
