CREATE TABLE IF NOT EXISTS mart.fact_stock_price (
    ticker    VARCHAR,
    date_key  INTEGER,
    open DOUBLE, high DOUBLE, low DOUBLE, close DOUBLE,
    volume    BIGINT,
    source    VARCHAR,
    loaded_at TIMESTAMP DEFAULT current_timestamp,
    PRIMARY KEY (ticker, date_key)
);

CREATE TABLE IF NOT EXISTS mart.fact_financial_reports (
    ticker      VARCHAR,
    report_type VARCHAR,
    item_id     BIGINT,
    item_name   VARCHAR,
    parent_id   BIGINT,
    level       INTEGER,
    year        INTEGER,
    quarter     INTEGER,
    value       DOUBLE,
    PRIMARY KEY (ticker, report_type, year, quarter, item_id)
);

CREATE TABLE IF NOT EXISTS mart.fact_foreign_trading (
    ticker          VARCHAR,
    date_key        INTEGER,
    foreign_buy_vol BIGINT,
    foreign_buy_val DOUBLE,
    foreign_sell_vol BIGINT,
    foreign_sell_val DOUBLE,
    net_vol         BIGINT,
    net_val         DOUBLE,
    room_left       BIGINT,
    ownership_pct   DOUBLE,
    PRIMARY KEY (ticker, date_key)
);

CREATE TABLE IF NOT EXISTS mart.fact_financial_summary (
    ticker                  VARCHAR,
    year                    INTEGER,
    quarter                 INTEGER,
    period                  VARCHAR,
    revenue_bvnd            DOUBLE,
    net_profit_bvnd         DOUBLE,
    current_assets_bvnd     DOUBLE,
    non_current_assets_bvnd DOUBLE,
    total_assets_bvnd       DOUBLE,
    total_liabilities_bvnd  DOUBLE,
    equity_bvnd             DOUBLE,
    operating_cash_flow_bvnd DOUBLE,
    PRIMARY KEY (ticker, year, quarter)
);

CREATE TABLE IF NOT EXISTS mart.fact_corporate_events (
    ticker     VARCHAR,
    event_date DATE,
    event_type VARCHAR,
    event_desc VARCHAR,
    dividend   DOUBLE,
    ratio      DOUBLE,
    source     VARCHAR,
    PRIMARY KEY (ticker, event_date, event_type, event_desc)
);

CREATE TABLE IF NOT EXISTS mart.fact_exchange_rate (
    date_key INTEGER, currency VARCHAR, buy DOUBLE, transfer DOUBLE, sell DOUBLE,
    source VARCHAR,
    PRIMARY KEY (date_key, currency, source)
);

CREATE TABLE IF NOT EXISTS mart.fact_interest_rate (
    date_key INTEGER, bank VARCHAR, term VARCHAR, rate_pct DOUBLE,
    PRIMARY KEY (date_key, bank, term)
);

CREATE TABLE IF NOT EXISTS mart.fact_news (
    news_id       VARCHAR PRIMARY KEY,
    title         VARCHAR,
    author        VARCHAR,
    source        VARCHAR,
    category      VARCHAR,
    info_type     VARCHAR,
    published_at  TIMESTAMP,
    crawled_at    TIMESTAMP,
    summary       VARCHAR,
    full_text     VARCHAR,
    url           VARCHAR,
    image_url     VARCHAR,
    sentiment     DOUBLE,
    payload_path  VARCHAR,
    raw_file_path VARCHAR
);

CREATE TABLE IF NOT EXISTS mart.fact_documents (
    doc_id          VARCHAR PRIMARY KEY,
    ticker          VARCHAR,
    title           VARCHAR,
    source          VARCHAR,
    category        VARCHAR,
    info_type       VARCHAR,
    doc_type        VARCHAR,
    fiscal_year     INTEGER,
    fiscal_period   VARCHAR,
    is_consolidated BOOLEAN,
    is_audited      BOOLEAN,
    published_date  DATE,
    crawled_at      TIMESTAMP,
    document_url    VARCHAR,
    file_info_id    BIGINT,
    payload_path    VARCHAR
);

CREATE TABLE IF NOT EXISTS mart.bridge_news_ticker (
    news_id         VARCHAR,
    ticker          VARCHAR,
    relevance_score DOUBLE,
    PRIMARY KEY (news_id, ticker)
);

CREATE TABLE IF NOT EXISTS mart.fact_global_macro (
    date_key       INTEGER,
    full_date      DATE,
    symbol         VARCHAR,
    indicator_name VARCHAR,
    close_price    DOUBLE,
    PRIMARY KEY (date_key, symbol)
);

CREATE TABLE IF NOT EXISTS mart.fact_dividends (
    ticker         VARCHAR,
    year           INTEGER,
    cash_dividend  DOUBLE,
    stock_dividend DOUBLE,
    total_assets   DOUBLE,
    equity         DOUBLE,
    PRIMARY KEY (ticker, year)
);

CREATE TABLE IF NOT EXISTS mart.fact_market_index (
    symbol     VARCHAR,
    index_name VARCHAR,
    trade_date DATE,
    date_key   INTEGER,
    open       DOUBLE,
    high       DOUBLE,
    low        DOUBLE,
    close      DOUBLE,
    volume     BIGINT,
    change_val DOUBLE,
    change_pct DOUBLE,
    PRIMARY KEY (symbol, date_key)
);
