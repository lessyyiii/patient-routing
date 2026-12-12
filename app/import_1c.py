import argparse
import csv
from pathlib import Path

from .cli import run_command
from .db import connect


HEADERS = [
    "Код",
    "Наименование",
    "Вид",
    "СвободенСМинуты",
]


def read_resources(path):
    resources = []
    codes = set()
    names = set()

    with Path(path).open(
        "r", encoding="utf-8-sig", newline=""
    ) as source:
        reader = csv.reader(source, delimiter=";", strict=True)

        if next(reader, None) != HEADERS:
            raise ValueError(
                "Неверный заголовок CSV. Ожидается: "
                + ";".join(HEADERS)
            )

        for row in reader:
            line = reader.line_num

            if not row or all(not value.strip() for value in row):
                continue

            if len(row) != 4:
                raise ValueError(
                    f"Строка {line}: должно быть ровно 4 поля"
                )

            code, name, kind, free_text = [
                value.strip() for value in row
            ]

            for label, value, limit in [
                ("Код", code, 32),
                ("Наименование", name, 128),
                ("Вид", kind, 64),
            ]:
                if not value or len(value) > limit:
                    raise ValueError(
                        f"Строка {line}: поле «{label}» "
                        f"должно содержать от 1 до {limit} символов"
                    )

            try:
                free_at = int(free_text)
            except ValueError:
                raise ValueError(
                    f"Строка {line}: время должно быть целым числом"
                ) from None

            if not 0 <= free_at <= 2147483647:
                raise ValueError(
                    f"Строка {line}: время вне допустимого диапазона"
                )

            if code.casefold() in codes:
                raise ValueError(
                    f"Строка {line}: повтор кода {code}"
                )

            if name.casefold() in names:
                raise ValueError(
                    f"Строка {line}: повтор наименования {name}"
                )

            codes.add(code.casefold())
            names.add(name.casefold())
            resources.append((code, name, kind, free_at))

    if not resources:
        raise ValueError("CSV не содержит ресурсов")

    return resources


def import_resources(path):
    # Проверяем весь файл до изменения базы.
    resources = read_resources(path)

    conn = connect()
    cursor = None

    try:
        cursor = conn.cursor()

        # Блокируем таблицу до завершения транзакции,
        # чтобы параллельный импорт не создал дубликаты.
        cursor.execute(
            "SELECT code FROM dbo.resource "
            "WITH (TABLOCKX, HOLDLOCK)"
        )
        cursor.fetchall()

        added = 0
        updated = 0

        for code, name, kind, free_at in resources:
            cursor.execute(
                """
                UPDATE dbo.resource
                SET name = %s, kind = %s, free_at_min = %s
                WHERE code = %s
                """,
                (name, kind, free_at, code),
            )

            if cursor.rowcount:
                updated += 1
            else:
                cursor.execute(
                    """
                    INSERT INTO dbo.resource
                        (code, name, kind, free_at_min)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (code, name, kind, free_at),
                )
                added += 1

        # Алгоритм маршрутизации различает ресурсы по имени.
        cursor.execute(
            """
            SELECT name
            FROM dbo.resource
            GROUP BY name
            HAVING COUNT(*) > 1
            """
        )
        duplicate = cursor.fetchone()

        if duplicate:
            raise ValueError(
                f"В базе повторяется имя ресурса: {duplicate[0]}"
            )

        conn.commit()

        print(f"Прочитано ресурсов: {len(resources)}")
        print(f"Добавлено: {added}")
        print(f"Обновлено: {updated}")

    except Exception:
        conn.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Импорт ресурсов из CSV 1С"
    )
    parser.add_argument(
        "--file",
        default="/srv/exchange/resources_from_1c.csv",
    )
    args = parser.parse_args()
    return run_command(lambda: import_resources(args.file))


if __name__ == "__main__":
    raise SystemExit(main())
