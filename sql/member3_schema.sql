-- Member 3: warehouse definition (MySQL 8+). Safe to run repeatedly.
CREATE DATABASE IF NOT EXISTS NovaMart_ETL_DB CHARACTER SET utf8mb4;
USE NovaMart_ETL_DB;

CREATE TABLE IF NOT EXISTS customers (
    customer_id       VARCHAR(20)  PRIMARY KEY,
    customer_name     VARCHAR(100) NOT NULL,
    email             VARCHAR(150) NOT NULL UNIQUE,
    city              VARCHAR(60)  NOT NULL,
    registration_date DATE         NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id     VARCHAR(20)   PRIMARY KEY,
    product_name   VARCHAR(100)  NOT NULL,
    category       VARCHAR(60)   NOT NULL,
    standard_price DECIMAL(12,2) NOT NULL CHECK (standard_price > 0),
    active_flag    CHAR(1)       NOT NULL CHECK (active_flag IN ('Y','N'))
);

CREATE TABLE IF NOT EXISTS stores (
    store_id   VARCHAR(20)  PRIMARY KEY,
    store_name VARCHAR(100) NOT NULL,
    city       VARCHAR(60)  NOT NULL,
    region     VARCHAR(40)  NOT NULL
);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id             VARCHAR(40)  PRIMARY KEY,
    batch_name         VARCHAR(100) NOT NULL,
    load_mode          VARCHAR(20)  NOT NULL,
    source_file        VARCHAR(255) NOT NULL,
    start_time         DATETIME(3)  NOT NULL,
    end_time           DATETIME(3)  NULL,
    duration_seconds   DECIMAL(10,3) NULL,
    status             ENUM('running','success','partial_success','failed') NOT NULL,
    source_row_count   INT NOT NULL DEFAULT 0,
    valid_row_count    INT NOT NULL DEFAULT 0,
    rejected_row_count INT NOT NULL DEFAULT 0,
    loaded_row_count   INT NOT NULL DEFAULT 0,
    inserted_count     INT NOT NULL DEFAULT 0,
    updated_count      INT NOT NULL DEFAULT 0,
    unchanged_count    INT NOT NULL DEFAULT 0,
    skipped_count      INT NOT NULL DEFAULT 0,
    error_stage        VARCHAR(40) NULL,
    error_details      TEXT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    order_id     VARCHAR(20)   PRIMARY KEY,
    order_date   DATE          NOT NULL,
    customer_id  VARCHAR(20)   NOT NULL,
    product_id   VARCHAR(20)   NOT NULL,
    store_id     VARCHAR(20)   NOT NULL,
    quantity     INT           NOT NULL CHECK (quantity > 0),
    unit_price   DECIMAL(12,2) NOT NULL CHECK (unit_price > 0),
    discount     DECIMAL(12,2) NOT NULL CHECK (discount >= 0),
    gross_amount DECIMAL(14,2) NOT NULL CHECK (gross_amount >= 0),
    net_sales    DECIMAL(14,2) NOT NULL CHECK (net_sales >= 0),
    run_id       VARCHAR(40)   NOT NULL,
    loaded_at    TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (product_id)  REFERENCES products(product_id),
    FOREIGN KEY (store_id)    REFERENCES stores(store_id),
    FOREIGN KEY (run_id)      REFERENCES etl_run_log(run_id),
    INDEX idx_sales_date (order_date)
);

-- Raw landing copy of every incoming sales row. Deliberately has no unique order_id.
CREATE TABLE IF NOT EXISTS staging_sales (
    staging_id  BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id      VARCHAR(40) NOT NULL,
    source_row  INT NOT NULL,
    order_id    TEXT, order_date TEXT, customer_id TEXT, product_id TEXT,
    quantity    TEXT, unit_price TEXT, discount TEXT, store_id TEXT,
    load_action VARCHAR(12) NOT NULL,
    UNIQUE KEY uq_staging_row (run_id, source_row),
    FOREIGN KEY (run_id) REFERENCES etl_run_log(run_id)
);

CREATE TABLE IF NOT EXISTS rejected_records (
    reject_id        BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id           VARCHAR(40)  NOT NULL,
    source_file      VARCHAR(255) NOT NULL,
    source_row       INT NOT NULL,
    record_key       VARCHAR(50),
    rejection_reason VARCHAR(500) NOT NULL,
    issue_type       ENUM('rejected','review') NOT NULL,
    raw_data         JSON NOT NULL,
    rejected_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_reject (run_id, source_file, source_row),
    FOREIGN KEY (run_id) REFERENCES etl_run_log(run_id)
);
