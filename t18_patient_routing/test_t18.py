from t18_patient_routing.core import Patient, Resource, route, sla_report


def by_pid(log):
    return {r["pid"]: r for r in log}


def test_urgent_patient_goes_first_when_both_waiting():
    res = [Resource("D", "терапевт", free_at=10)]
    pats = [Patient("low", 5, 0, "терапевт"), Patient("high", 2, 5, "терапевт")]
    log = route(pats, res)
    assert [r["pid"] for r in log] == ["high", "low"]


def test_idle_resource_serves_immediately():
    log = route([Patient("a", 3, 7, "терапевт")], [Resource("D", "терапевт")])
    assert by_pid(log)["a"]["wait"] == 0


def test_picks_earliest_free_resource_of_right_kind():
    res = [Resource("D1", "терапевт", free_at=50), Resource("D2", "терапевт", free_at=0), Resource("S", "хирург", free_at=0)]
    log = route([Patient("a", 3, 0, "терапевт")], res)
    assert log[0]["resource"] == "D2"


def test_no_resource_of_required_kind():
    log = route([Patient("a", 3, 0, "кардиолог")], [Resource("D", "терапевт")])
    assert log[0]["wait"] is None
    assert sla_report(log)["unroutable"] == ["a"]


def test_sla_breach_detected_for_critical_patient():
    res = [Resource("D", "терапевт", free_at=30)]
    log = route([Patient("crit", 1, 0, "терапевт")], res)
    assert log[0]["ok"] is False
    assert sla_report(log)["breaches"] == ["crit"]


def test_everyone_is_eventually_served():
    res = [Resource("D", "терапевт")]
    pats = [Patient("p%s" % i, 4, i, "терапевт") for i in range(6)]
    log = route(pats, res)
    assert sorted(r["pid"] for r in log) == sorted(p.pid for p in pats)
    waits = [r["wait"] for r in log]
    assert waits == sorted(waits)            # один врач, один приоритет: очередь FIFO


def test_free_resource_is_not_blocked_by_busy_one():
    # терапевт занят до 20, а хирург свободен: критический пациент к хирургу приходит в момент 3 и не ждёт
    res = [Resource("D", "терапевт"), Resource("S", "хирург")]
    pats = [Patient("p1", 5, 0, "терапевт"), Patient("p2", 5, 1, "терапевт"), Patient("crit", 1, 3, "хирург", 40)]
    log = by_pid(route(pats, res))
    assert log["crit"]["wait"] == 0 and log["crit"]["ok"]
    assert log["p2"]["wait"] == 19


def test_resource_is_never_double_booked():
    res = [Resource("D", "терапевт")]
    pats = [Patient("p%s" % i, 3, 0, "терапевт", 15) for i in range(4)]
    starts = sorted(r["wait"] for r in route(pats, res))
    assert all(b - a >= 15 for a, b in zip(starts, starts[1:]))
