from kit.report import table

from .core import Patient, Resource, route, sla_report


def main():
    resources = [Resource("Врач-1", "терапевт"), Resource("Хирург-1", "хирург")]
    patients = [Patient("p1", 5, 0, "терапевт"), Patient("p2", 5, 1, "терапевт"), Patient("p3", 2, 2, "терапевт"),
                Patient("p4", 1, 3, "хирург", 40), Patient("p5", 3, 4, "кардиолог")]
    log = route(patients, resources)
    print(table(log, [("pid", "пациент"), ("resource", "ресурс"), ("wait", "ожидание"), ("ok", "в SLA"), ("note", "примечание")]))
    print(sla_report(log))


if __name__ == "__main__":
    main()
