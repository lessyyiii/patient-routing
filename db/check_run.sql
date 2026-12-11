USE patient_routing;
GO

-- Выбираем последний сохранённый запуск.
DECLARE @run_id INT = (
    SELECT MAX(id)
    FROM dbo.routing_run
);

-- Назначения пациентов.
SELECT
    rr.run_id,
    p.code AS patient_code,
    res.name AS resource_name,
    rr.start_min,
    rr.wait_min,
    rr.sla_limit_min,
    rr.sla_ok,
    rr.note
FROM dbo.routing_result AS rr
INNER JOIN dbo.patient AS p
    ON p.id = rr.patient_id
LEFT JOIN dbo.resource AS res
    ON res.id = rr.resource_id
WHERE rr.run_id = @run_id
ORDER BY p.code;

-- Отклонённые входные записи.
SELECT
    run_id,
    source_code,
    raw_data,
    reason
FROM dbo.rejected
WHERE run_id = @run_id;

-- Количество записей в этом запуске.
SELECT
    @run_id AS run_id,
    (
        SELECT COUNT(*)
        FROM dbo.routing_result
        WHERE run_id = @run_id
    ) AS result_count,
    (
        SELECT COUNT(*)
        FROM dbo.rejected
        WHERE run_id = @run_id
    ) AS rejected_count;
GO