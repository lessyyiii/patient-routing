"""Проверки самостоятельной доработки планировщика."""

from t18_patient_routing.core import Patient, Resource, route, sla_report


def test_free_doctor_with_less_assigned_work_is_selected_after_idle_gap():
    resources = [Resource("А", "терапевт"), Resource("Б", "терапевт", free_at=100)]
    patients = [
        Patient("first", 3, 0, "терапевт", 10),
        Patient("second", 3, 100, "терапевт", 10),
    ]
    rows = route(patients, resources)

    assert rows[0]["resource"] == "А"
    assert rows[1]["resource"] == "Б"
    assert rows[1]["start"] == 100


def test_equal_workload_uses_assignment_count_then_name():
    resources = [Resource("Б", "терапевт"), Resource("А", "терапевт")]
    patients = [
        Patient("a", 3, 0, "терапевт", 20),
        Patient("b", 3, 0, "терапевт", 10),
        Patient("c", 3, 10, "терапевт", 10),
        Patient("d", 3, 20, "терапевт", 5),
    ]
    rows = route(patients, resources)

    assert [row["resource"] for row in rows] == ["А", "Б", "Б", "А"]


def test_resource_input_order_does_not_change_equal_load_assignments():
    patients = [Patient("a", 3, 0, "терапевт"), Patient("b", 3, 0, "терапевт")]
    first = route(patients, [Resource("Б", "терапевт"), Resource("А", "терапевт")])
    second = route(patients, [Resource("А", "терапевт"), Resource("Б", "терапевт")])

    assert first == second


def test_result_includes_start_finish_limit_and_excess():
    row = route([Patient("p", 2, 3, "терапевт", 7)], [Resource("Врач", "терапевт", 20)])[0]

    assert (row["start"], row["finish"], row["wait"]) == (20, 27, 17)
    assert (row["sla_limit"], row["sla_excess"]) == (10, 7)


def test_no_resources_is_explained_without_counting_missing_as_sla_breach():
    rows = route([Patient("p", 1, 0, "хирург")], [])
    summary = sla_report(rows)

    assert rows[0]["start"] is None
    assert rows[0]["sla_excess"] is None
    assert summary["unroutable"] == ["p"]
    assert summary["breach_count"] == 0
    assert summary["sla_rate"] is None


def test_empty_input_returns_empty_report():
    assert route([], []) == []
    summary = sla_report([])
    assert summary["patients"] == 0
    assert summary["max_wait"] == 0
