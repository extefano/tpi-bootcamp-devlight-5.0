-- Esquema OLTP: Brazilian E-Commerce by Olist + Marketing Funnel
-- Basado en https://github.com/mara/mara-olist-ecommerce-data
-- Nota: las PKs, FKs e índices se crean después de la carga masiva (ver 02_constraints_and_indexes.sql).

DROP SCHEMA IF EXISTS ecommerce CASCADE;
CREATE SCHEMA ecommerce;

DROP SCHEMA IF EXISTS marketing CASCADE;
CREATE SCHEMA marketing;

-- ============================================================================
-- Esquema ecommerce (9 tablas principales)
-- ============================================================================

CREATE TABLE ecommerce.customers (
    customer_id              TEXT NOT NULL,
    customer_unique_id       TEXT NOT NULL,
    customer_zip_code_prefix VARCHAR(5),
    customer_city            TEXT,
    customer_state           VARCHAR(2)
);

CREATE TABLE ecommerce.geolocation (
    geolocation_zip_code_prefix VARCHAR(5),
    geolocation_lat             DOUBLE PRECISION,
    geolocation_lng             DOUBLE PRECISION,
    geolocation_city            TEXT,
    geolocation_state           VARCHAR(2)
);

CREATE TABLE ecommerce.product_category_name_translations (
    product_category_name         TEXT NOT NULL,
    product_category_name_english TEXT NOT NULL
);

CREATE TABLE ecommerce.products (
    product_id                 TEXT NOT NULL,
    product_category_name      TEXT,
    product_name_lenght        INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty         INTEGER,
    product_weight_g           INTEGER,
    product_length_cm          INTEGER,
    product_height_cm          INTEGER,
    product_width_cm           INTEGER
);

CREATE TABLE ecommerce.sellers (
    seller_id              TEXT NOT NULL,
    seller_zip_code_prefix VARCHAR(5),
    seller_city            TEXT,
    seller_state           VARCHAR(2)
);

CREATE TABLE ecommerce.orders (
    order_id                      TEXT NOT NULL,
    customer_id                   TEXT NOT NULL,
    order_status                  TEXT NOT NULL,
    order_purchase_timestamp      TIMESTAMP,
    order_approved_at             TIMESTAMP WITH TIME ZONE,
    order_delivered_carrier_date  TIMESTAMP WITH TIME ZONE,
    order_delivered_customer_date TIMESTAMP WITH TIME ZONE,
    order_estimated_delivery_date TIMESTAMP WITH TIME ZONE
);

CREATE TABLE ecommerce.order_items (
    order_id            TEXT NOT NULL,
    order_item_id       INTEGER NOT NULL,
    product_id          TEXT NOT NULL,
    seller_id           TEXT NOT NULL,
    shipping_limit_date TIMESTAMP WITH TIME ZONE,
    price               DOUBLE PRECISION,
    freight_value       DOUBLE PRECISION
);

CREATE TABLE ecommerce.order_payments (
    order_id             TEXT NOT NULL,
    payment_sequential   INTEGER NOT NULL,
    payment_type         TEXT,
    payment_installments INTEGER,
    payment_value        DOUBLE PRECISION
);

CREATE TABLE ecommerce.order_reviews (
    review_id               TEXT NOT NULL,
    order_id                TEXT NOT NULL,
    review_score            INTEGER,
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP WITH TIME ZONE,
    review_answer_timestamp TIMESTAMP WITH TIME ZONE
);

-- ============================================================================
-- Esquema marketing (2 tablas del funnel de vendedores Olist)
-- ============================================================================

CREATE TABLE marketing.marketing_qualified_leads (
    mql_id             TEXT NOT NULL,
    first_contact_date DATE,
    landing_page_id    TEXT,
    origin             TEXT
);

CREATE TABLE marketing.closed_deals (
    mql_id                        TEXT NOT NULL,
    seller_id                     TEXT,
    sdr_id                        TEXT,
    sr_id                         TEXT,
    won_date                      TIMESTAMP WITH TIME ZONE,
    business_segment              TEXT,
    lead_type                     TEXT,
    lead_behaviour_profile        TEXT,
    has_company                   TEXT,
    has_gtin                      TEXT,
    average_stock                 TEXT,
    business_type                 TEXT,
    declared_product_catalog_size DOUBLE PRECISION,
    declared_monthly_revenue      DOUBLE PRECISION
);
