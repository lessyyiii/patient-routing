USE patient_routing_restore_test;
GO

SELECT DB_NAME() AS current_database;

SELECT TABLE_NAME AS table_name
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

SELECT
    (SELECT COUNT(*) FROM dbo.resource) AS resource_count,
    (SELECT COUNT(*) FROM dbo.patient) AS patient_count,
    (SELECT COUNT(*) FROM dbo.routing_run) AS run_count,
    (SELECT COUNT(*) FROM dbo.routing_result) AS result_count,
    (SELECT COUNT(*) FROM dbo.rejected) AS rejected_count;