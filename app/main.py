"""Команды приложения маршрутизации пациентов."""

import argparse
import logging

from kit.report import table
from t18_patient_routing.core import Patient, sla_report

from .db import connect, init_schema
from .repository import load_patients, load_resources, save_run
from .service import process


def show_results(results, rejected):
    columns = [
        ("pid", "Пациент"),
        ("resource", "Ресурс"),
        ("wait", "Ожидание"),
        ("ok", "В SLA"),
        ("note", "Примечание"),
    ]

    print(table(results, columns))

    summary = sla_report(results)

    print(f"Обработано корректных пациентов: {summary['patients']}")
    print(f"Среднее ожидание: {summary['avg_wait']} мин")
    print(f"Максимальное ожидание: {summary['max_wait']} мин")
    print(f"В SLA: {summary['sla_rate']}% назначенных пациентов")
    print(f"Нарушения SLA: {summary['breaches']}")
    print(f"Без подходящего ресурса: {summary['unroutable']}")
    print(f"Отклонено входных записей: {len(rejected)}")

    for patient, reason in rejected:
        print(f"Отклонён {patient.pid}: {reason}")


def execute(command, with_invalid=False):
    conn = connect()

    try:
        patients = load_patients(conn)
        resources = load_resources(conn)

        print(f"Загружено пациентов из базы: {len(patients)}")
        print(f"Загружено ресурсов: {len(resources)}")

        if with_invalid:
            patients.append(
                Patient(
                    pid="bad-demo",
                    triage=9,
                    arrival=0,
                    needs="терапевт",
                    duration=20,
                )
            )
            print("Добавлена проверочная запись с приоритетом 9")

        results, rejected = process(patients, resources)

        if command == "run":
            run_id = save_run(conn, patients, results, rejected)
            conn.commit()
            print(f"Сохранён запуск №{run_id}")
        else:
            conn.rollback()
            print("Предварительный расчёт: данные не сохраняются")

        show_results(results, rejected)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="Сервис маршрутизации пациентов"
    )
    parser.add_argument("command", choices=["init", "preview", "run"])
    parser.add_argument(
        "--with-invalid",
        action="store_true",
        help="Добавить проверочного пациента с неверным приоритетом",
    )
    args = parser.parse_args()

    if args.command == "init":
        init_schema()
    else:
        execute(args.command, args.with_invalid)


if __name__ == "__main__":
    main()
