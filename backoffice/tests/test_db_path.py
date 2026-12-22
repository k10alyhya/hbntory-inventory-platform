"""Tests that the database path can be set with DATABASE_PATH."""
import os
import subprocess
import sys
from pathlib import Path

BACKOFFICE_DIR = Path(__file__).resolve().parent.parent
CODE = "from app.db.database import DB_PATH; print(DB_PATH)"


def run_with_env(extra):
    """Run Python in a fresh process and return the printed DB_PATH."""
    # DB_PATH يتحدد وقت الـ import، فنشغّل عملية جديدة لكل حالة
    env = {k: v for k, v in os.environ.items() if k != "DATABASE_PATH"}
    env.update(extra)
    result = subprocess.run(
        [sys.executable, "-c", CODE],
        cwd=BACKOFFICE_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def test_default_path_is_next_to_database_py():
    """Without the variable, the database stays in app/db/."""
    path = Path(run_with_env({}))
    assert path.parts[-3:] == ("app", "db", "hbntory.db")


def test_env_variable_changes_path(tmp_path):
    """DATABASE_PATH replaces the default path."""
    wanted = tmp_path / "custom.db"
    assert run_with_env({"DATABASE_PATH": str(wanted)}) == str(wanted)


def test_empty_env_variable_uses_default():
    """An empty DATABASE_PATH falls back to the default path."""
    path = Path(run_with_env({"DATABASE_PATH": ""}))
    assert path.parts[-3:] == ("app", "db", "hbntory.db")
