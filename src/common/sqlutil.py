"""Read .sql files into individual statements."""
from __future__ import annotations

from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def statements(filename: str) -> list:
    """Return (name, statement) pairs. '-- name: x' lines label the next statement.

    The project's SQL files contain no semicolons inside strings or comments.
    """
    result, name, lines = [], None, []
    for line in (SQL_DIR / filename).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("-- name:"):
            name = stripped.split(":", 1)[1].strip()
        elif stripped and not stripped.startswith("--"):
            lines.append(line)
            if stripped.endswith(";"):
                sql = "\n".join(lines).rstrip().rstrip(";")
                if not sql.upper().startswith("USE "):
                    result.append((name, sql))
                    name = None
                lines = []
    return result
