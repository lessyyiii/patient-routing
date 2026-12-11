"""Чтение исходных данных для маршрутизации."""
import json
from dataclasses import asdict

from t18_patient_routing.core import SLA_MIN
from t18_patient_routing.core import Patient, Resource


def load_patients(conn):
    """Загружает пациентов и преобразует их в объекты Patient."""
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT code, triage, arrival_min, needs, duration_min
            FROM dbo.patient
            ORDER BY arrival_min, code
            """
        )

        return [
            Patient(
                pid=code,
                triage=triage,
                arrival=arrival,
                needs=needs,
                duration=duration,
            )
            for code, triage, arrival, needs, duration in cur.fetchall()
        ]
    finally:
        cur.close()


def load_resources(conn):
    """Загружает ресурсы с их исходным временем освобождения."""
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT name, kind, free_at_min
            FROM dbo.resource
            ORDER BY code
            """
        )

        return [
            Resource(
                name=name,
                kind=kind,
                free_at=free_at,
            )
            for name, kind, free_at in cur.fetchall()
        ]
    finally:
        cur.close()


def save_run(conn, patients, results, rejected):
    """Сохраняет запуск. Подтверждение транзакции выполняет вызывающий код."""
    cur = conn.cursor()

    try:
        cur.execute("SELECT code, id FROM dbo.patient")
        patient_ids = dict(cur.fetchall())

        cur.execute("SELECT name, id FROM dbo.resource")
        resource_ids = dict(cur.fetchall())

        patients_by_code = {p.pid: p for p in patients}

        cur.execute(
            """
            INSERT INTO dbo.routing_run
            OUTPUT INSERTED.id
            DEFAULT VALUES
            """
        )
        run_id = cur.fetchone()[0]

        for result in results:
            patient = patients_by_code[result["pid"]]
            resource_name = result["resource"]

            if resource_name is None:
                resource_id = None
                start_min = None
                wait_min = None
                sla_ok = None
            else:
                resource_id = resource_ids[resource_name]
                wait_min = result["wait"]
                start_min = patient.arrival + wait_min
                sla_ok = int(result["ok"])

            cur.execute(
                """
                INSERT INTO dbo.routing_result (
                    run_id,
                    patient_id,
                    resource_id,
                    start_min,
                    wait_min,
                    sla_limit_min,
                    sla_ok,
                    note
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    run_id,
                    patient_ids[patient.pid],
                    resource_id,
                    start_min,
                    wait_min,
                    SLA_MIN[patient.triage],
                    sla_ok,
                    result["note"],
                ),
            )

        for patient, reason in rejected:
            source_code = (
                patient.pid[:32]
                if isinstance(patient.pid, str)
                else None
            )

            cur.execute(
                """
                INSERT INTO dbo.rejected (
                    run_id,
                    source_code,
                    raw_data,
                    reason
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    run_id,
                    source_code,
                    json.dumps(
                        asdict(patient),
                        ensure_ascii=False,
                        default=str,
                    ),
                    reason[:512],
                ),
            )

        return run_id
    finally:
        cur.close()
