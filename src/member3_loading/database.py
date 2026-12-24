"""Member 3: MySQL connection and schema creation."""
from __future__ import annotations

import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, Engine
from sqlalchemy.exc import OperationalError

from src.common.errors import DatabaseUnavailableError
from src.common.sqlutil import statements


def _engine(settings, database: str | None) -> Engine:
    url = URL.create("mysql+pymysql", username=settings.db_user,
                     password=settings.db_password, host=settings.db_host,
                     port=settings.db_port, database=database,
                     query={"charset": "utf8mb4"})
    return create_engine(url, pool_pre_ping=True,
                         connect_args={"connect_timeout": settings.connect_timeout})


def connect(settings, logger, create: bool = True, reset: bool = False) -> Engine:
    """Connect with retries, optionally creating (or resetting) the warehouse."""
    error = None
    for attempt in range(1, settings.connect_retries + 2):
        try:
            server = _engine(settings, None)
            with server.begin() as conn:
                if reset:
                    conn.exec_driver_sql(f"DROP DATABASE IF EXISTS `{settings.db_name}`")
                if create:
                    for _, sql in statements("member3_schema.sql"):
                        sql = sql.replace("NovaMart_ETL_DB", settings.db_name)
                        if sql.lstrip().upper().startswith("CREATE DATABASE"):
                            conn.exec_driver_sql(sql)
                            conn.exec_driver_sql(f"USE `{settings.db_name}`")
                        else:
                            conn.exec_driver_sql(sql)
            server.dispose()
            engine = _engine(settings, settings.db_name)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return engine
        except OperationalError as exc:
            error = exc.orig
            logger.error("Database connection attempt %s failed: %s", attempt, error)
            if attempt <= settings.connect_retries:
                time.sleep(settings.retry_delay)
    raise DatabaseUnavailableError(
        f"Cannot use MySQL at {settings.db_host}:{settings.db_port}: {error}")
