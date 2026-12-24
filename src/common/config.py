"""Load settings from config/config.ini, .env and environment variables."""
from __future__ import annotations

import configparser
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from src.common.errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    db_host: str
    db_port: int
    db_user: str
    db_password: str
    db_name: str
    connect_retries: int
    retry_delay: float
    connect_timeout: int
    source_dir: Path
    processed_dir: Path
    rejected_dir: Path
    reports_dir: Path
    logs_dir: Path
    master_files: dict
    batches: dict
    batch_name: str
    load_mode: str
    chunk_size: int
    date_formats: list
    min_valid_percentage: float
    empty_sales_policy: str


def load_settings(config_path: str | Path | None = None) -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    path = Path(config_path) if config_path else PROJECT_ROOT / "config" / "config.ini"
    parser = configparser.ConfigParser(interpolation=None)
    if not parser.read(path, encoding="utf-8"):
        raise ConfigError(f"Configuration file not found: {path}")
    try:
        db, paths = parser["database"], parser["paths"]
        pipe, rules = parser["pipeline"], parser["validation"]
        password = db.get("password", "")
        if password.startswith("${"):
            password = ""
        env = os.environ.get

        def folder(key: str) -> Path:
            return PROJECT_ROOT / paths[key]

        name = env("NOVAMART_DB_NAME", db["name"])
        if not name.replace("_", "").isalnum():
            raise ConfigError("Database name may contain only letters, digits and underscores")
        settings = Settings(
            db_host=env("NOVAMART_DB_HOST", db["host"]),
            db_port=int(env("NOVAMART_DB_PORT", db["port"])),
            db_user=env("NOVAMART_DB_USER", db["user"]),
            db_password=env("NOVAMART_DB_PASSWORD", password),
            db_name=name,
            connect_retries=db.getint("connect_retries"),
            retry_delay=db.getfloat("retry_delay_seconds"),
            connect_timeout=db.getint("connect_timeout_seconds"),
            source_dir=folder("source_dir"),
            processed_dir=folder("processed_dir"),
            rejected_dir=folder("rejected_dir"),
            reports_dir=folder("reports_dir"),
            logs_dir=folder("logs_dir"),
            master_files={n: paths[f"{n}_file"] for n in ("customers", "products", "stores")},
            batches=dict(parser["batches"]),
            batch_name=pipe["batch_name"],
            load_mode=pipe["load_mode"],
            chunk_size=pipe.getint("chunk_size"),
            date_formats=[f.strip() for f in rules["date_formats"].split(",")],
            min_valid_percentage=rules.getfloat("min_valid_percentage"),
            empty_sales_policy=rules["empty_sales_policy"].lower(),
        )
    except (KeyError, ValueError) as exc:
        raise ConfigError(f"Invalid configuration: {exc}") from exc
    if settings.load_mode not in ("full", "incremental") or settings.chunk_size < 1:
        raise ConfigError("load_mode must be full/incremental and chunk_size at least 1")
    for directory in (settings.processed_dir, settings.rejected_dir,
                      settings.reports_dir, settings.logs_dir):
        directory.mkdir(parents=True, exist_ok=True)
    return settings
