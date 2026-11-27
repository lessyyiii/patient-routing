"""Отчёты: текстовая таблица, столбик из символов, CSV (формат обмена с 1С: ';', UTF-8 с BOM)."""
import csv
from pathlib import Path


def table(rows, columns):
    """rows - список словарей, columns - список (ключ, заголовок)."""
    cells = [[str(r.get(k, "")) for k, _ in columns] for r in rows]
    widths = [max([len(h)] + [len(c[i]) for c in cells]) for i, (_, h) in enumerate(columns)]
    line = "  ".join(h.ljust(w) for (_, h), w in zip(columns, widths))
    out = [line, "  ".join("-" * w for w in widths)]
    out += ["  ".join(c.ljust(w) for c, w in zip(row, widths)) for row in cells]
    return "\n".join(out)


def bar(value, maximum, width=20):
    if maximum <= 0:
        return ""
    n = max(0, min(width, round(width * value / maximum)))
    return "#" * n + "." * (width - n)


def write_csv(path, rows, fields):
    with Path(path).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))
