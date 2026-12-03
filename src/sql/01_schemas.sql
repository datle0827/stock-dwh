CREATE SCHEMA IF NOT EXISTS meta;
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS mart;

CREATE TABLE IF NOT EXISTS meta.file_registry (
    file_id      VARCHAR PRIMARY KEY,
    source       VARCHAR,
    dataset      VARCHAR,
    file_path    VARCHAR,
    fetched_at   TIMESTAMP,
    size_bytes   BIGINT
);
