-- Создание базы, если она ещё не существует.
IF DB_ID(N'patient_routing') IS NULL
BEGIN
    CREATE DATABASE patient_routing;
END;
GO

-- Дальнейшие команды выполняются в базе проекта.
USE patient_routing;
GO

-- Исходные данные пациентов.
IF OBJECT_ID(N'dbo.patient', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.patient (
        id INT IDENTITY(1, 1)
            CONSTRAINT PK_patient PRIMARY KEY,

        code NVARCHAR(32) NOT NULL
            CONSTRAINT UQ_patient_code UNIQUE,

        triage INT NOT NULL,
        arrival_min INT NOT NULL,
        needs NVARCHAR(64) NOT NULL,
        duration_min INT NOT NULL,

        CONSTRAINT CK_patient_code
            CHECK (LEN(LTRIM(RTRIM(code))) > 0),

        CONSTRAINT CK_patient_triage
            CHECK (triage BETWEEN 1 AND 5),

        CONSTRAINT CK_patient_arrival
            CHECK (arrival_min >= 0),

        CONSTRAINT CK_patient_needs
            CHECK (LEN(LTRIM(RTRIM(needs))) > 0),

        CONSTRAINT CK_patient_duration
            CHECK (duration_min > 0)
    );
END;
GO

-- Справочник ресурсов.
IF OBJECT_ID(N'dbo.resource', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.resource (
        id INT IDENTITY(1, 1)
            CONSTRAINT PK_resource PRIMARY KEY,

        code NVARCHAR(32) NOT NULL
            CONSTRAINT UQ_resource_code UNIQUE,

        name NVARCHAR(128) NOT NULL,
        kind NVARCHAR(64) NOT NULL,
        free_at_min INT NOT NULL
            CONSTRAINT DF_resource_free_at DEFAULT (0),

        CONSTRAINT CK_resource_code
            CHECK (LEN(LTRIM(RTRIM(code))) > 0),

        CONSTRAINT CK_resource_name
            CHECK (LEN(LTRIM(RTRIM(name))) > 0),

        CONSTRAINT CK_resource_kind
            CHECK (LEN(LTRIM(RTRIM(kind))) > 0),

        CONSTRAINT CK_resource_free_at
            CHECK (free_at_min >= 0)
    );
END;
GO
-- История запусков распределения.
IF OBJECT_ID(N'dbo.routing_run', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.routing_run (
        id INT IDENTITY(1, 1)
            CONSTRAINT PK_routing_run PRIMARY KEY,

        created_at DATETIME2 NOT NULL
            CONSTRAINT DF_routing_run_created
            DEFAULT (SYSUTCDATETIME())
    );
END;
GO

-- Результаты распределения пациентов.
IF OBJECT_ID(N'dbo.routing_result', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.routing_result (
        id INT IDENTITY(1, 1)
            CONSTRAINT PK_routing_result PRIMARY KEY,

        run_id INT NOT NULL,
        patient_id INT NOT NULL,
        resource_id INT NULL,

        start_min INT NULL,
        wait_min INT NULL,
        sla_limit_min INT NOT NULL,
        sla_ok BIT NULL,

        note NVARCHAR(512) NOT NULL
            CONSTRAINT DF_routing_result_note DEFAULT (N''),

        CONSTRAINT FK_result_run
            FOREIGN KEY (run_id)
            REFERENCES dbo.routing_run(id),

        CONSTRAINT FK_result_patient
            FOREIGN KEY (patient_id)
            REFERENCES dbo.patient(id),

        CONSTRAINT FK_result_resource
            FOREIGN KEY (resource_id)
            REFERENCES dbo.resource(id),

        CONSTRAINT UQ_result_run_patient
            UNIQUE (run_id, patient_id),

        CONSTRAINT CK_result_sla_limit
            CHECK (sla_limit_min >= 0),

        CONSTRAINT CK_result_state
            CHECK (
                (
                    resource_id IS NULL
                    AND start_min IS NULL
                    AND wait_min IS NULL
                    AND sla_ok IS NULL
                    AND LEN(LTRIM(RTRIM(note))) > 0
                )
                OR
                (
                    resource_id IS NOT NULL
                    AND start_min IS NOT NULL
                    AND wait_min IS NOT NULL
                    AND sla_ok IS NOT NULL
                    AND start_min >= 0
                    AND wait_min >= 0
                    AND start_min >= wait_min
                    AND sla_ok = CASE
                        WHEN wait_min <= sla_limit_min THEN 1
                        ELSE 0
                    END
                )
            )
    );
END;
GO

-- Некорректные входные данные.
IF OBJECT_ID(N'dbo.rejected', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.rejected (
        id INT IDENTITY(1, 1)
            CONSTRAINT PK_rejected PRIMARY KEY,

        run_id INT NOT NULL,
        source_code NVARCHAR(32) NULL,
        raw_data NVARCHAR(MAX) NOT NULL,
        reason NVARCHAR(512) NOT NULL,

        CONSTRAINT FK_rejected_run
            FOREIGN KEY (run_id)
            REFERENCES dbo.routing_run(id),

        CONSTRAINT CK_rejected_reason
            CHECK (LEN(LTRIM(RTRIM(reason))) > 0)
    );
END;
GO
-- Начальный справочник ресурсов.
INSERT INTO dbo.resource (code, name, kind, free_at_min)
SELECT
    src.code,
    src.name,
    src.kind,
    src.free_at_min
FROM (
    VALUES
        (N'D-001', N'Врач-1', N'терапевт', 0),
        (N'S-001', N'Хирург-1', N'хирург', 0)
) AS src (code, name, kind, free_at_min)
WHERE NOT EXISTS (
    SELECT 1
    FROM dbo.resource AS existing
    WHERE existing.code = src.code
);
GO

-- Начальные данные пациентов.
INSERT INTO dbo.patient (
    code,
    triage,
    arrival_min,
    needs,
    duration_min
)
SELECT
    src.code,
    src.triage,
    src.arrival_min,
    src.needs,
    src.duration_min
FROM (
    VALUES
        (N'p1', 5, 0, N'терапевт', 20),
        (N'p2', 5, 1, N'терапевт', 20),
        (N'p3', 2, 2, N'терапевт', 20),
        (N'p4', 1, 3, N'хирург', 40),
        (N'p5', 3, 4, N'кардиолог', 20)
) AS src (code, triage, arrival_min, needs, duration_min)
WHERE NOT EXISTS (
    SELECT 1
    FROM dbo.patient AS existing
    WHERE existing.code = src.code
);
GO