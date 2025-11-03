-- ==============================================================
-- DIMENSIONES
-- ==============================================================

CREATE TABLE DimCows (
                         cow_key      INTEGER PRIMARY KEY AUTOINCREMENT,
                         cow_id       INTEGER NOT NULL UNIQUE,
                         name         TEXT    NOT NULL,
                         birthdate    TEXT    NOT NULL               -- ISO‑8601 (YYYY‑MM‑DD)
);

CREATE TABLE DimSensors (
                            sensor_key   INTEGER PRIMARY KEY AUTOINCREMENT,
                            sensor_id    TEXT    NOT NULL UNIQUE,       -- UUID
                            unit         TEXT    NOT NULL CHECK(unit IN ('kg','L')),
                            sensor_type  TEXT    NOT NULL CHECK(sensor_type IN ('weight','milk'))
);

CREATE TABLE DimDate (
                         date_key     INTEGER PRIMARY KEY AUTOINCREMENT,
                         date         TEXT    NOT NULL UNIQUE,       -- YYYY‑MM‑DD
                         year         INTEGER NOT NULL,
                         month        INTEGER NOT NULL,
                         day          INTEGER NOT NULL,
                         day_of_week  INTEGER NOT NULL,             -- 1=Mon … 7=Sun
                         is_weekend   INTEGER NOT NULL              -- 0/1
);

-- ==============================================================
-- TABLA DE HECHOS
-- ==============================================================

CREATE TABLE FactMeasurements (
                                  fact_key     INTEGER PRIMARY KEY AUTOINCREMENT,
                                  cow_id      INTEGER NOT NULL REFERENCES DimCows(cow_id),
                                  sensor_id   INTEGER NOT NULL REFERENCES DimSensors(sensor_id),
                                  date_key     INTEGER NOT NULL REFERENCES DimDate(date_key),
                                  timestamp    TEXT    NOT NULL,            -- ISO‑8601 con hora
                                  value        REAL    NOT NULL
);

-- Índices de ayuda para los reportes
CREATE INDEX idx_fact_cow_date   ON FactMeasurements(cow_key, date_key);
CREATE INDEX idx_fact_sensor_date ON FactMeasurements(sensor_key, date_key);
CREATE INDEX idx_fact_timestamp  ON FactMeasurements(timestamp);
