"""Статистика без numpy: достаточно для учебных задач."""
import math


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def stdev(xs):
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    if n == 0:
        return 0.0
    mid = n // 2
    return xs[mid] if n % 2 else (xs[mid - 1] + xs[mid]) / 2


def mad(xs):
    """Медианное абсолютное отклонение - устойчивая к выбросам мера разброса."""
    m = median(xs)
    return median(abs(x - m) for x in xs)


def zscores(xs):
    xs = list(xs)
    m, s = mean(xs), stdev(xs)
    return [0.0 if s == 0 else (x - m) / s for x in xs]


def percentile(xs, p):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def linfit(xs, ys):
    """Метод наименьших квадратов: возвращает (наклон, свободный член)."""
    n = len(xs)
    mx, my = mean(xs), mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if n < 2 or den == 0:
        return 0.0, my
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    return slope, my - slope * mx
