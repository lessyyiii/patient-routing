"""Перегрузка: точные ожидания, SLA, приоритет и независимые специализации."""

from collections import defaultdict

import pytest

from app.service import process
from t18_patient_routing.core import Patient, Resource, route, sla_report


def batch(count, duration=20):
    return [Patient(f"p{i:05d}", 3, 0, "терапевт", duration) for i in range(count)]


@pytest.mark.parametrize("count", [10, 100, 1000])
def test_many_patients_one_resource_have_exact_waits(count):
    results, rejected = process(batch(count), [Resource("Врач", "терапевт")])
    summary = sla_report(results)

    assert rejected == []
    assert len({row["pid"] for row in results}) == count
    assert [row["wait"] for row in results] == list(range(0, count * 20, 20))
    assert summary["max_wait"] == (count - 1) * 20
    assert summary["avg_wait"] == (count - 1) * 10
    assert summary["breach_count"] == count - 2
    assert summary["unroutable"] == []


def test_increasing_queue_increases_wait_and_sla_breaches():
    small = sla_report(route(batch(5), [Resource("Врач", "терапевт")]))
    large = sla_report(route(batch(100), [Resource("Врач", "терапевт")]))

    assert large["avg_wait"] > small["avg_wait"]
    assert large["max_wait"] > small["max_wait"]
    assert large["breach_count"] > small["breach_count"]


@pytest.mark.parametrize("resource_count", [1, 2, 5])
def test_parallel_resources_reduce_queue_by_exact_capacity(resource_count):
    resources = [Resource(f"Врач-{i}", "терапевт") for i in range(resource_count)]
    results = route(batch(200, duration=10), resources)

    assert [row["wait"] for row in results] == [
        (i // resource_count) * 10 for i in range(200)
    ]
    assert sum(row["wait"] for row in results) == sum(
        (i // resource_count) * 10 for i in range(200)
    )


def test_urgent_arrival_overtakes_waiting_but_does_not_interrupt_service():
    patients = batch(100)
    patients.append(Patient("urgent", 1, 1, "терапевт", 5))
    results = route(patients, [Resource("Врач", "терапевт")])
    by_pid = {row["pid"]: row for row in results}

    assert [row["pid"] for row in results[:2]] == ["p00000", "urgent"]
    assert by_pid["p00000"]["finish"] == 20
    assert by_pid["urgent"]["start"] == 20
    assert by_pid["urgent"]["wait"] == 19
    assert by_pid["p00001"]["start"] == 25


def test_arrival_at_release_time_participates_in_priority_choice():
    patients = batch(100)
    patients.append(Patient("urgent", 1, 20, "терапевт", 5))
    results = route(patients, [Resource("Врач", "терапевт")])
    urgent = next(row for row in results if row["pid"] == "urgent")

    assert urgent["start"] == 20
    assert urgent["wait"] == 0
    assert urgent["ok"] is True


def test_overloaded_therapist_does_not_block_free_surgeon():
    patients = batch(1000)
    patients.append(Patient("surgery", 1, 3, "хирург", 40))
    resources = [Resource("Врач", "терапевт"), Resource("Хирург", "хирург")]
    results = route(patients, resources)
    surgery = next(row for row in results if row["pid"] == "surgery")

    assert surgery["start"] == 3
    assert surgery["wait"] == 0
    assert surgery["resource"] == "Хирург"


@pytest.mark.parametrize("wait, expected", [(9, True), (10, True), (11, False)])
def test_sla_boundary_under_initial_resource_load(wait, expected):
    patient = Patient("urgent", 2, 0, "терапевт")
    row = route([patient], [Resource("Врач", "терапевт", free_at=wait)])[0]

    assert row["wait"] == wait
    assert row["ok"] is expected
    assert row["sla_excess"] == max(0, wait - 10)


def test_thousand_mixed_duration_patients_have_no_overlapping_assignments():
    patients = [
        Patient(f"p{i:05d}", 1 + i % 5, i // 10, "терапевт", 1 + i % 17)
        for i in range(1000)
    ]
    resources = [Resource(f"Врач-{i}", "терапевт") for i in range(3)]
    results = route(patients, resources)
    intervals = defaultdict(list)

    assert len(results) == len(patients)
    assert len({row["pid"] for row in results}) == len(patients)
    for row in results:
        assert row["start"] >= row["arrival"]
        assert row["wait"] == row["start"] - row["arrival"]
        intervals[row["resource"]].append((row["start"], row["finish"]))
    for appointments in intervals.values():
        appointments.sort()
        assert all(end <= start for (_, end), (start, _) in zip(appointments, appointments[1:]))
