"""Проверки корректных и некорректных входных данных."""

from dataclasses import replace

import pytest

from app.validate import validate_patient, validate_resource
from t18_patient_routing.core import Patient, Resource


BASE_PATIENT = Patient(
    pid="p1",
    triage=3,
    arrival=0,
    needs="терапевт",
    duration=20,
)


@pytest.mark.parametrize("triage", [1, 5])
def test_priority_boundaries_are_valid(triage):
    patient = replace(BASE_PATIENT, triage=triage)
    assert validate_patient(patient) == []


@pytest.mark.parametrize(
    "changes, expected",
    [
        ({"triage": 0}, "Приоритет должен быть от 1 до 5"),
        ({"triage": 6}, "Приоритет должен быть от 1 до 5"),
        ({"triage": True}, "Приоритет должен быть целым числом"),
        (
            {"arrival": -1},
            "Время поступления не может быть отрицательным",
        ),
        ({"duration": 0}, "Длительность должна быть положительной"),
        ({"pid": "   "}, "Код пациента: значение не заполнено"),
        ({"needs": ""}, "Требуемый ресурс: значение не заполнено"),
    ],
)
def test_invalid_patient_is_rejected(changes, expected):
    patient = replace(BASE_PATIENT, **changes)
    assert expected in validate_patient(patient)


def test_resource_available_at_zero_is_valid():
    resource = Resource("Врач-1", "терапевт", free_at=0)
    assert validate_resource(resource) == []


def test_negative_resource_availability_is_rejected():
    resource = Resource("Врач-1", "терапевт", free_at=-1)

    assert (
        "Время освобождения не может быть отрицательным"
        in validate_resource(resource)
    )


def test_resource_without_kind_is_rejected():
    resource = Resource("Врач-1", "", free_at=0)

    assert (
        "Вид ресурса: значение не заполнено"
        in validate_resource(resource)
    )
