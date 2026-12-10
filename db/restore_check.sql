USE master;
GO

RESTORE FILELISTONLY
FROM DISK = N'/var/opt/mssql/data/patient_routing_initial.bak';
GO