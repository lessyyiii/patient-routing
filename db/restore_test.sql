USE master;
GO

-- Защита от повторного восстановления поверх существующей базы.
IF DB_ID(N'patient_routing_restore_test') IS NOT NULL
BEGIN
    RAISERROR(
        N'Тестовая база уже существует. Восстановление остановлено.',
        16,
        1
    );
    RETURN;
END;

RESTORE DATABASE patient_routing_restore_test
FROM DISK = N'/var/opt/mssql/data/patient_routing_initial.bak'
WITH
    MOVE N'patient_routing'
        TO N'/var/opt/mssql/data/patient_routing_restore_test.mdf',
    MOVE N'patient_routing_log'
        TO N'/var/opt/mssql/data/patient_routing_restore_test_log.ldf',
    RECOVERY,
    CHECKSUM,
    STATS = 10;
GO