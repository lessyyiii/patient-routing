"""Проверка данных и выполнение маршрутизации."""

from dataclasses import replace

from t18_patient_routing.core import route

from .validate import validate_patient, validate_resource


def process(patients, resources):
    """Возвращает результаты маршрутизации и отклонённых пациентов."""
    resource_names = set()

    for resource in resources:
        errors = validate_resource(resource)

        if errors:
            raise ValueError(
                f"Некорректный ресурс: {'; '.join(errors)}"
            )

        if resource.name in resource_names:
            raise ValueError(
                f"Повторяется название ресурса: {resource.name}"
            )

        resource_names.add(resource.name)

    accepted = []
    rejected = []
    patient_codes = set()

    for patient in patients:
        errors = validate_patient(patient)

        if not errors:
            if patient.pid in patient_codes:
                errors.append("Повторяется код пациента")
            else:
                patient_codes.add(patient.pid)

        if errors:
            rejected.append((patient, "; ".join(errors)))
        else:
            accepted.append(patient)

    # Алгоритм изменяет free_at. Передаём ему копии ресурсов.
    working_resources = [replace(r) for r in resources]
    results = route(accepted, working_resources)

    return results, rejected
