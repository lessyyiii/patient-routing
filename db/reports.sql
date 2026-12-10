USE patient_routing;
GO

-- Отчёт 1. Загрузка ресурсов по всем сохранённым запускам.
-- Ресурсы без назначений тоже включаются в отчёт.
SELECT
    res.code AS resource_code,
    res.name AS resource_name,
    res.kind,
    COUNT(rr.id) AS assignment_count,
    AVG(CAST(rr.wait_min AS DECIMAL(10, 2))) AS avg_wait_min,
    SUM(
        CASE WHEN rr.sla_ok = 0 THEN 1 ELSE 0 END
    ) AS sla_breach_count
FROM dbo.resource AS res
LEFT JOIN dbo.routing_result AS rr
    ON rr.resource_id = res.id
GROUP BY res.code, res.name, res.kind
ORDER BY res.code;
GO

-- Отчёт 2. Подробные результаты распределения.
SELECT
    run.id AS run_id,
    run.created_at,
    p.code AS patient_code,
    p.triage,
    p.needs,
    res.name AS resource_name,
    rr.start_min,
    rr.wait_min,
    rr.sla_limit_min,
    CASE
        WHEN rr.resource_id IS NULL
            THEN N'Нет подходящего ресурса'
        WHEN rr.sla_ok = 1
            THEN N'SLA соблюдён'
        ELSE N'SLA нарушен'
    END AS result_status,
    rr.note
FROM dbo.routing_result AS rr
INNER JOIN dbo.routing_run AS run
    ON run.id = rr.run_id
INNER JOIN dbo.patient AS p
    ON p.id = rr.patient_id
LEFT JOIN dbo.resource AS res
    ON res.id = rr.resource_id
ORDER BY run.id DESC, p.arrival_min, p.code;
GO

-- Отчёт 3. Сводка запусков за последние 24 часа.
-- Даты запусков сравниваются в UTC.
SELECT
    run.id AS run_id,
    run.created_at,
    COUNT(rr.id) AS processed_count,
    COUNT(rr.resource_id) AS assigned_count,
    AVG(CAST(rr.wait_min AS DECIMAL(10, 2))) AS avg_wait_min,
    SUM(
        CASE WHEN rr.sla_ok = 0 THEN 1 ELSE 0 END
    ) AS sla_breach_count,
    SUM(
        CASE
            WHEN rr.id IS NOT NULL AND rr.resource_id IS NULL
                THEN 1
            ELSE 0
        END
    ) AS unroutable_count,
    (
        SELECT COUNT(*)
        FROM dbo.rejected AS rej
        WHERE rej.run_id = run.id
    ) AS rejected_count
FROM dbo.routing_run AS run
LEFT JOIN dbo.routing_result AS rr
    ON rr.run_id = run.id
WHERE run.created_at >= DATEADD(
    HOUR, -24, SYSUTCDATETIME()
)
GROUP BY run.id, run.created_at
ORDER BY run.created_at DESC, run.id DESC;
GO