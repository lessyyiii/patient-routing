import argparse
import csv
from pathlib import Path

from .cli import run_command
from .db import connect


HEADERS = [
    "Запуск",
    "Пациент",
    "Приоритет",
    "Специализация",
    "Ресурс",
    "НачалоМин",
    "ОжиданиеМин",
    "ЛимитSLA",
    "Статус",
    "Примечание",
]


def export_results(path, run_id=None):
    conn = connect()
    cursor = None

    try:
        cursor = conn.cursor()

        if run_id is None:
            cursor.execute("SELECT MAX(id) FROM dbo.routing_run")
            run_id = cursor.fetchone()[0]

        if run_id is None:
            raise ValueError(
                "В базе нет сохранённых запусков маршрутизации"
            )

        cursor.execute(
            """
            SELECT
                rr.run_id,
                p.code,
                p.triage,
                p.needs,
                r.name,
                rr.start_min,
                rr.wait_min,
                rr.sla_limit_min,
                CASE
                    WHEN rr.resource_id IS NULL
                        THEN N'Нет ресурса'
                    WHEN rr.sla_ok = 1
                        THEN N'В SLA'
                    ELSE N'Нарушен SLA'
                END AS status,
                rr.note
            FROM dbo.routing_result AS rr
            INNER JOIN dbo.patient AS p
                ON p.id = rr.patient_id
            LEFT JOIN dbo.resource AS r
                ON r.id = rr.resource_id
            WHERE rr.run_id = %s
            ORDER BY p.code
            """,
            (run_id,),
        )

        rows = cursor.fetchall()

        if not rows:
            raise ValueError(
                f"Для запуска {run_id} нет результатов"
            )

    finally:
        if cursor is not None:
            cursor.close()
        conn.close()

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    with target.open(
        "w", encoding="utf-8-sig", newline=""
    ) as destination:
        writer = csv.writer(destination, delimiter=";")
        writer.writerow(HEADERS)
        writer.writerows(rows)

    print(f"Выгружен запуск: {run_id}")
    print(f"Строк результатов: {len(rows)}")
    print(f"Файл: {target}")


def main():
    parser = argparse.ArgumentParser(
        description="Выгрузка результатов в CSV для 1С"
    )
    parser.add_argument(
        "--file",
        default="/srv/exchange/routing_report.csv",
    )
    parser.add_argument("--run-id", type=int)
    args = parser.parse_args()

    return run_command(lambda: export_results(args.file, args.run_id))


if __name__ == "__main__":
    raise SystemExit(main())
