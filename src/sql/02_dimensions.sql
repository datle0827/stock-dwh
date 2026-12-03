CREATE TABLE IF NOT EXISTS mart.dim_date (
    date_key     INTEGER PRIMARY KEY,
    full_date    DATE,
    year         SMALLINT, quarter SMALLINT, month SMALLINT, day SMALLINT,
    day_of_week  SMALLINT, is_weekend BOOLEAN
);

CREATE TABLE IF NOT EXISTS mart.dim_company (
    ticker            VARCHAR PRIMARY KEY,
    company_name      VARCHAR,
    short_name        VARCHAR,
    industry          VARCHAR,
    exchange          VARCHAR,
    is_vn30           BOOLEAN DEFAULT FALSE,
    is_hnx30          BOOLEAN DEFAULT FALSE,
    is_vnindex        BOOLEAN DEFAULT FALSE,
    is_hnxindex       BOOLEAN DEFAULT FALSE,
    is_upcom          BOOLEAN DEFAULT FALSE,
    index_basket      VARCHAR,
    charter_capital   DOUBLE,
    issue_share       DOUBLE,
    outstanding_share DOUBLE,
    established_year  INTEGER,
    no_employees      INTEGER,
    listing_date      VARCHAR,
    macrs             INTEGER
);

CREATE OR REPLACE VIEW mart.dim_company_profile AS
SELECT * FROM mart.dim_company;

CREATE TABLE IF NOT EXISTS mart.dim_source (
    source_id   INTEGER PRIMARY KEY,
    source_name VARCHAR UNIQUE,
    source_type VARCHAR
);
