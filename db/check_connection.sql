SELECT
    @@VERSION AS server_version,
    DB_NAME() AS current_database,
    SUSER_SNAME() AS login_name;