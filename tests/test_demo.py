"""Демонстрационные сценарии и параметры перегрузки."""

import json
import subprocess
import sys

import pytest

from t18_patient_routing.core import route, sla_report
from t18_patient_routing.demo import build_scenario


def test_basic_demo_preserves_five_patient_scenario():
    patients, resources = build_scenario("basic")
    summary = sla_report(route(patients, resources))
    assert summary["patients"] == 5
    assert summary["breaches"] == ["p3"]
    assert summary["unroutable"] == ["p5"]
    assert summary["avg_wait"] == 14.2


def test_overload_demo_has_exact_parallel_capacity():
    patients, resources = build_scenario("overload", 12, 3)
    summary = sla_report(route(patients, resources))
    assert summary["assigned_count"] == 12
    assert summary["max_wait"] == 60
    assert summary["avg_wait"] == 30
    assert summary["breach_count"] == 6


def test_demo_json_contains_full_results():
    result = subprocess.run(
        [sys.executable, "-m", "t18_patient_routing.demo", "--scenario", "overload",
         "--patients", "30", "--resources", "2", "--json"],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert len(payload["results"]) == 30
    assert payload["summary"]["max_wait"] == 280
    assert list(payload["assignments"].values()) == [15, 15]


@pytest.mark.parametrize("count", ["0", "-1"])
def test_demo_rejects_nonpositive_patient_count(count):
    result = subprocess.run(
        [sys.executable, "-m", "t18_patient_routing.demo", "--patients", count],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 2
    assert "положительным" in result.stderr
    assert "Traceback" not in result.stderr


def test_app_has_regular_package_initializer():
    import app

    assert app.__file__.endswith("__init__.py")
