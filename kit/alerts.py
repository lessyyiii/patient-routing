"""Правила-тревоги, заданные данными: имя метрики, оператор, порог."""
import operator
from dataclasses import dataclass

OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le, "==": operator.eq}


@dataclass(frozen=True)
class Rule:
    name: str
    metric: str
    op: str
    threshold: float
    severity: str = "warning"


@dataclass(frozen=True)
class Alert:
    rule: str
    severity: str
    value: float
    message: str


def evaluate(rules, metrics):
    """metrics - словарь {имя: значение}. Правила для отсутствующих метрик пропускаются."""
    out = []
    for r in rules:
        if r.metric in metrics and OPS[r.op](metrics[r.metric], r.threshold):
            v = metrics[r.metric]
            out.append(Alert(r.name, r.severity, v, "%s: %s=%s %s %s" % (r.name, r.metric, v, r.op, r.threshold)))
    return out
