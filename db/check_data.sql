USE patient_routing;
GO

SELECT
    code,
    name,
    kind,
    free_at_min
FROM dbo.resource
ORDER BY code;

SELECT
    code,
    triage,
    arrival_min,
    needs,
    duration_min
FROM dbo.patient
ORDER BY arrival_min, code;

SELECT
    (SELECT COUNT(*) FROM dbo.resource) AS resource_count,
    (SELECT COUNT(*) FROM dbo.patient) AS patient_count,
    (SELECT COUNT(*) FROM dbo.routing_run) AS run_count,
    (SELECT COUNT(*) FROM dbo.routing_result) AS result_count,
    (SELECT COUNT(*) FROM dbo.rejected) AS rejected_count;