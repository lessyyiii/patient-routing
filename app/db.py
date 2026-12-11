"""Подключение к SQL Server и создание схемы базы."""

import logging
import re
import time
from pathlib import Path

from . import config


log = logging.getLogger(__name__)

INIT_SQL = Path(__file__).resolve().parent.parent / "db" / "init.sql"


def connect(database=None, autocommit=False, retries=10, delay=2):
    """Открывает соединение с повторными попытками."""
    import pymssql

    if not config.DB_PASSWORD:
        raise RuntimeError("Не задана переменная DB_PASSWORD")

    for attempt in range(1, retries + 1):
        try:
            return pymssql.connect(
                server=config.DB_HOST,
                port=str(config.DB_PORT),
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                database=database or config.DB_NAME,
                charset="UTF-8",
                login_timeout=5,
                timeout=30,
                autocommit=autocommit,
            )
        except pymssql.OperationalError:
            if attempt == retries:
                raise

            log.warning(
                "Подключение к базе пока не удалось: попытка %s/%s",
                attempt,
                retries,
            )
            time.sleep(delay)


def init_schema():
    """Выполняет подготовленный db/init.sql."""
    if config.DB_NAME != "patient_routing":
        raise RuntimeError(
            "Наш init.sql создаёт базу patient_routing. "
            "Проверьте DB_NAME в настройках."
        )

    script = INIT_SQL.read_text(encoding="utf-8-sig")

    batches = re.split(
        r"^[ \t]*GO[ \t]*\r?$",
        script,
        flags=re.MULTILINE | re.IGNORECASE,
    )

    conn = connect(database="master", autocommit=True)

    try:
        cur = conn.cursor()

        try:
            for batch in batches:
                if batch.strip():
                    cur.execute(batch)
        finally:
            cur.close()
    finally:
        conn.close()

    log.info("Схема и начальные данные подготовлены")


def check_connection():
    """Читает имя базы и количество исходных записей."""
    conn = connect()

    try:
        cur = conn.cursor()

        try:
            cur.execute(
                """
                SELECT
                    DB_NAME(),
                    (SELECT COUNT(*) FROM dbo.patient),
                    (SELECT COUNT(*) FROM dbo.resource)
                """
            )
            database, patients, resources = cur.fetchone()

            print(f"База: {database}")
            print(f"Пациентов: {patients}")
            print(f"Ресурсов: {resources}")
        finally:
            cur.close()
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    check_connection()
