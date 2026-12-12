"""Событийная маршрутизация: отдельные очереди и балансировка нагрузки врачей.

Учебные модели Patient, Resource и пределы SLA сохранены. Планировщик
переработан: нет повторного перебора всей общей очереди при каждом событии.
"""

import heapq
from collections import defaultdict
from dataclasses import dataclass


SLA_MIN = {1: 0, 2: 10, 3: 30, 4: 60, 5: 120}


@dataclass
class Resource:
    name: str
    kind: str
    free_at: int = 0


@dataclass(frozen=True)
class Patient:
    pid: str
    triage: int
    arrival: int
    needs: str
    duration: int = 20


class _ResourcePool:
    """Занятые врачи упорядочены по освобождению, свободные — по нагрузке."""

    def __init__(self, resources):
        self.resources = resources
        self.minutes = [0] * len(resources)
        self.counts = [0] * len(resources)
        self.busy = [(r.free_at, i) for i, r in enumerate(resources)]
        heapq.heapify(self.busy)
        self.ready = []

    def release(self, now):
        while self.busy and self.busy[0][0] <= now:
            _, index = heapq.heappop(self.busy)
            resource = self.resources[index]
            heapq.heappush(
                self.ready,
                (self.minutes[index], self.counts[index], resource.name, index),
            )

    def assign(self, now, duration):
        _, _, _, index = heapq.heappop(self.ready)
        resource = self.resources[index]
        resource.free_at = now + duration
        self.minutes[index] += duration
        self.counts[index] += 1
        heapq.heappush(self.busy, (resource.free_at, index))
        return resource


def _result(patient, resource, now):
    """Сохраняет прежние ключи результата и добавляет объяснимые показатели."""
    assigned = resource is not None
    wait = now - patient.arrival if assigned else None
    limit = SLA_MIN[patient.triage]
    return {
        "pid": patient.pid,
        "resource": resource.name if assigned else None,
        "wait": wait,
        "ok": assigned and wait <= limit,
        "note": "" if assigned else "нет такого ресурса",
        "arrival": patient.arrival,
        "start": now if assigned else None,
        "finish": now + patient.duration if assigned else None,
        "sla_limit": limit,
        "sla_excess": max(0, wait - limit) if assigned else None,
    }


def route(patients, resources):
    """Строгий приоритет среди пришедших, без прерывания начатого приёма.

    В каждый момент сначала учитываются ВСЕ новые поступления, затем
    освобождаются врачи. Из очереди специализации выбирается минимум
    (приоритет, поступление, код). Среди свободных врачей выбирается
    минимальная назначенная длительность, затем число назначений и имя.
    Если подходящих врачей пока нет, время скачком идёт к следующему
    поступлению или освобождению нужного врача. Входные данные должны
    быть проверены вызывающим сервисом; Resource.free_at изменяется.
    """
    grouped = defaultdict(list)
    for resource in resources:
        grouped[resource.kind].append(resource)
    pools = {kind: _ResourcePool(group) for kind, group in grouped.items()}
    waiting = defaultdict(list)
    pending = sorted(patients, key=lambda p: (p.arrival, p.triage, p.pid))
    results = []
    index = 0
    now = 0

    while index < len(pending) or waiting:
        if not waiting and index < len(pending):
            now = max(now, pending[index].arrival)

        while index < len(pending) and pending[index].arrival <= now:
            patient = pending[index]
            if patient.needs not in pools:
                result = _result(patient, None, patient.arrival)
                results.append((patient.arrival, patient.triage, patient.arrival, patient.pid, result))
            else:
                heapq.heappush(
                    waiting[patient.needs],
                    (patient.triage, patient.arrival, patient.pid, index, patient),
                )
            index += 1

        for kind in list(waiting):
            pool = pools[kind]
            pool.release(now)
            queue = waiting[kind]
            while queue and pool.ready:
                patient = heapq.heappop(queue)[-1]
                resource = pool.assign(now, patient.duration)
                result = _result(patient, resource, now)
                results.append((now, patient.triage, patient.arrival, patient.pid, result))
            if not queue:
                del waiting[kind]

        events = [pending[index].arrival] if index < len(pending) else []
        events.extend(pools[kind].busy[0][0] for kind in waiting)
        if events:
            now = min(events)

    # Одновременные назначения независимым врачам показываем в устойчивом порядке.
    results.sort(key=lambda item: item[:4])
    return [item[-1] for item in results]


def sla_report(log):
    """Статистика ожидания; неназначенные не включаются в среднее и долю SLA."""
    done = [row for row in log if row["wait"] is not None]
    breaches = [row["pid"] for row in done if not row["ok"]]
    return {
        "patients": len(log),
        "avg_wait": round(sum(row["wait"] for row in done) / len(done), 1) if done else 0,
        "breaches": breaches,
        "unroutable": [row["pid"] for row in log if row["wait"] is None],
        "assigned_count": len(done),
        "max_wait": max((row["wait"] for row in done), default=0),
        "breach_count": len(breaches),
        "sla_rate": round(100 * (len(done) - len(breaches)) / len(done), 1) if done else None,
    }
