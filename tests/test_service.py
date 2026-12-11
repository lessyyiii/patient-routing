"""Проверка общего сценария без базы данных."""

import pytest

from app.service import process
from t18_patient_routing.core import Patient, Resource


def test_invalid_patient_is_rejected_before_routing():
    patients = [
        Patient("good", 3, 0, "терапевт"),
        Patient("bad", 9, 0, "терапевт"),
    ]
    resources = [Resource("Врач-1", "терапевт")]

    results, rejected = process(patients, resources)

    assert [r["pid"] for r in results] == ["good"]
    assert len(rejected) == 1
    assert rejected[0][0].pid == "bad"
    assert "Приоритет должен быть от 1 до 5" in rejected[0][1]


def test_duplicate_patient_code_is_rejected():
    patients = [
        Patient("p1", 3, 0, "терапевт"),
        Patient("p1", 4, 1, "терапевт"),
    ]
    resources = [Resource("Врач-1", "терапевт")]

    results, rejected = process(patients, resources)

    assert len(results) == 1
    assert len(rejected) == 1
    assert "Повторяется код пациента" in rejected[0][1]


def test_processing_does_not_change_original_resource():
    resource = Resource("Врач-1", "терапевт", free_at=0)
    patients = [Patient("p1", 3, 0, "терапевт", duration=20)]

    results, rejected = process(patients, [resource])

    assert len(results) == 1
    assert rejected == []
    assert resource.free_at == 0


def test_missing_specialist_is_not_invalid_input():
    patients = [Patient("p1", 3, 0, "кардиолог")]
    resources = [Resource("Врач-1", "терапевт")]

    results, rejected = process(patients, resources)

    assert rejected == []
    assert len(results) == 1
    assert results[0]["resource"] is None
    assert results[0]["wait"] is None


def test_invalid_resource_stops_processing():
    patients = [Patient("p1", 3, 0, "терапевт")]
    resources = [Resource("Врач-1", "терапевт", free_at=-1)]

    with pytest.raises(ValueError, match="Некорректный ресурс"):
        process(patients, resources)
