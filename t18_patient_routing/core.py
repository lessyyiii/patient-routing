"""Тема 18. Маршрутизация пациентов: приоритеты, доступность ресурсов, SLA ожидания.

Время - целые минуты симуляции. Цепочка: очередь с приоритетом (триаж, затем время прибытия)
-> подбор ближайшего свободного подходящего ресурса -> назначение -> проверка SLA -> отчёт.
"""
import heapq
from dataclasses import dataclass

# предельное ожидание (мин) по категории триажа: 1 - реанимация ... 5 - плановый приём
SLA_MIN = {1: 0, 2: 10, 3: 30, 4: 60, 5: 120}


@dataclass
class Resource:
    name: str
    kind: str                 # терапевт, хирург, ...
    free_at: int = 0


@dataclass(frozen=True)
class Patient:
    pid: str
    triage: int
    arrival: int
    needs: str
    duration: int = 20


def route(patients, resources):
    """Событийная симуляция: в каждый момент берём самого срочного из пришедших пациентов."""
    pending = sorted(patients, key=lambda p: p.arrival)
    queue, i, now, log = [], 0, 0, []
    while i < len(pending) or queue:
        if not queue and i < len(pending):
            now = max(now, pending[i].arrival)
        while i < len(pending) and pending[i].arrival <= now:
            p = pending[i]
            heapq.heappush(queue, (p.triage, p.arrival, p.pid, p))
            i += 1
        placed = False
        deferred = []
        while queue:
            item = heapq.heappop(queue)
            p = item[3]
            cands = [r for r in resources if r.kind == p.needs]
            if not cands:
                log.append({"pid": p.pid, "resource": None, "wait": None, "ok": False, "note": "нет такого ресурса"})
                placed = True
                continue
            res = min(cands, key=lambda r: r.free_at)
            if res.free_at <= now:
                start = now
                res.free_at = start + p.duration
                wait = start - p.arrival
                log.append({"pid": p.pid, "resource": res.name, "wait": wait, "ok": wait <= SLA_MIN[p.triage], "note": ""})
                placed = True
            else:
                deferred.append(item)
        for it in deferred:
            heapq.heappush(queue, it)
        if not placed:
            # никто не может начать сейчас: время идёт до ближайшего события - освобождения ресурса
            # или прихода нового пациента (он может ждать другой, свободный ресурс)
            events = [r.free_at for r in resources if r.free_at > now]
            if i < len(pending) and pending[i].arrival > now:
                events.append(pending[i].arrival)
            now = min(events) if events else now + 1
    return log


def sla_report(log):
    done = [r for r in log if r["wait"] is not None]
    breaches = [r["pid"] for r in done if not r["ok"]]
    return {"patients": len(log), "avg_wait": round(sum(r["wait"] for r in done) / len(done), 1) if done else 0,
            "breaches": breaches, "unroutable": [r["pid"] for r in log if r["wait"] is None]}
