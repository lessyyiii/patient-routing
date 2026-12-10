USE master;
GO

BACKUP DATABASE patient_routing
TO DISK = N'/var/opt/mssql/data/patient_routing_initial.bak'
WITH
    COPY_ONLY,
    INIT,
    CHECKSUM,
    STATS = 10;
GO

RESTORE VERIFYONLY
FROM DISK = N'/var/opt/mssql/data/patient_routing_initial.bak'
WITH CHECKSUM;
GO