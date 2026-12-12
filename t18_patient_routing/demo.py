"""Демонстрация обычной очереди и управляемой перегрузки без базы данных."""

import argparse
import json
from collections import Counter

from .core import Patient, Resource, route, sla_report


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("значение должно быть положительным")
    return number


def build_scenario(scenario, patient_count=50, resource_count=1):
    if scenario == "basic":
        return (
            [
                Patient("p1", 5, 0, "терапевт"),
                Patient("p2", 5, 1, "терапевт"),
                Patient("p3", 2, 2, "терапевт"),
                Patient("p4", 1, 3, "хирург", 40),
                Patient("p5", 3, 4, "кардиолог"),
            ],
            [Resource("Врач-1", "терапевт"), Resource("Хирург-1", "хирург")],
        )
    return (
        [Patient(f"p{i:05d}", 3, 0, "терапевт", 20) for i in range(patient_count)],
        [Resource(f"Врач-{i + 1:03d}", "терапевт") for i in range(resource_count)],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=["basic", "overload"], default="basic")
    parser.add_argument("--patients", type=positive_integer, default=50)
    parser.add_argument("--resources", type=positive_integer, default=1)
    parser.add_argument("--json", action="store_true", help="Вывести полный результат в JSON")
    args = parser.parse_args()
    patients, resources = build_scenario(args.scenario, args.patients, args.resources)
    results = route(patients, resources)
    summary = sla_report(results)
    counts = dict(sorted(Counter(row["resource"] for row in results if row["resource"]).items()))

    if args.json:
        print(json.dumps({"results": results, "summary": summary, "assignments": counts}, ensure_ascii=False))
        return

    print(f"Сценарий: {args.scenario}; пациентов: {len(patients)}; ресурсов: {len(resources)}")
    print(f"{'Пациент':<12} {'Ресурс':<16} {'Начало':>8} {'Ожидание':>9} {'Сверх SLA':>10}")
    for row in results[:20]:
        print(
            f"{row['pid']:<12} {str(row['resource']):<16} "
            f"{str(row['start']):>8} {str(row['wait']):>9} {str(row['sla_excess']):>10}"
        )
    if len(results) > 20:
        print(f"Показаны первые 20 из {len(results)} результатов. Полный вывод: --json.")
    print(f"Назначено: {summary['assigned_count']}; без ресурса: {len(summary['unroutable'])}")
    print(f"Среднее ожидание: {summary['avg_wait']}; максимальное: {summary['max_wait']} мин")
    print(f"Нарушений SLA: {summary['breach_count']}; в SLA: {summary['sla_rate']}% назначенных")
    print(f"Число назначений по ресурсам: {counts}")


if __name__ == "__main__":
    main()
