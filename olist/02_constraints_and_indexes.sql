-- Primary Keys, Foreign Keys e índices para Olist (ejecutar después del COPY masivo)

-- Primary Keys
ALTER TABLE ecommerce.customers
    ADD CONSTRAINT pk_customers PRIMARY KEY (customer_id);

ALTER TABLE ecommerce.product_category_name_translations
    ADD CONSTRAINT pk_product_category_name_translations PRIMARY KEY (product_category_name);

ALTER TABLE ecommerce.products
    ADD CONSTRAINT pk_products PRIMARY KEY (product_id);

ALTER TABLE ecommerce.sellers
    ADD CONSTRAINT pk_sellers PRIMARY KEY (seller_id);

ALTER TABLE ecommerce.orders
    ADD CONSTRAINT pk_orders PRIMARY KEY (order_id);

ALTER TABLE ecommerce.order_items
    ADD CONSTRAINT pk_order_items PRIMARY KEY (order_id, order_item_id);

ALTER TABLE ecommerce.order_payments
    ADD CONSTRAINT pk_order_payments PRIMARY KEY (order_id, payment_sequential);

ALTER TABLE ecommerce.order_reviews
    ADD CONSTRAINT pk_order_reviews PRIMARY KEY (review_id, order_id);

ALTER TABLE marketing.marketing_qualified_leads
    ADD CONSTRAINT pk_marketing_qualified_leads PRIMARY KEY (mql_id);

ALTER TABLE marketing.closed_deals
    ADD CONSTRAINT pk_closed_deals PRIMARY KEY (mql_id);

-- Foreign Keys verificadas contra los CSVs crudos
-- Nota: products.product_category_name NO lleva FK estricta porque 2 categorías
-- ('pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos') faltan en el CSV de traducción.
-- Nota: closed_deals.seller_id NO lleva FK estricta porque 462 leads cerrados no tienen ventas en sellers.

ALTER TABLE ecommerce.orders
    ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
        REFERENCES ecommerce.customers (customer_id);

ALTER TABLE ecommerce.order_items
    ADD CONSTRAINT fk_order_items_order FOREIGN KEY (order_id)
        REFERENCES ecommerce.orders (order_id);

ALTER TABLE ecommerce.order_items
    ADD CONSTRAINT fk_order_items_product FOREIGN KEY (product_id)
        REFERENCES ecommerce.products (product_id);

ALTER TABLE ecommerce.order_items
    ADD CONSTRAINT fk_order_items_seller FOREIGN KEY (seller_id)
        REFERENCES ecommerce.sellers (seller_id);

ALTER TABLE ecommerce.order_payments
    ADD CONSTRAINT fk_order_payments_order FOREIGN KEY (order_id)
        REFERENCES ecommerce.orders (order_id);

ALTER TABLE ecommerce.order_reviews
    ADD CONSTRAINT fk_order_reviews_order FOREIGN KEY (order_id)
        REFERENCES ecommerce.orders (order_id);

ALTER TABLE marketing.closed_deals
    ADD CONSTRAINT fk_closed_deals_mql FOREIGN KEY (mql_id)
        REFERENCES marketing.marketing_qualified_leads (mql_id);

-- Índices para JOINs y consultas analíticas (Metabase / SQL)
CREATE INDEX ix_customers_unique_id    ON ecommerce.customers (customer_unique_id);
CREATE INDEX ix_customers_zip          ON ecommerce.customers (customer_zip_code_prefix);
CREATE INDEX ix_sellers_zip            ON ecommerce.sellers (seller_zip_code_prefix);
CREATE INDEX ix_geolocation_zip        ON ecommerce.geolocation (geolocation_zip_code_prefix);
CREATE INDEX ix_orders_customer        ON ecommerce.orders (customer_id);
CREATE INDEX ix_orders_purchase_ts     ON ecommerce.orders (order_purchase_timestamp);
CREATE INDEX ix_orders_status          ON ecommerce.orders (order_status);
CREATE INDEX ix_order_items_product    ON ecommerce.order_items (product_id);
CREATE INDEX ix_order_items_seller     ON ecommerce.order_items (seller_id);
CREATE INDEX ix_order_payments_order   ON ecommerce.order_payments (order_id);
CREATE INDEX ix_order_reviews_order    ON ecommerce.order_reviews (order_id);
CREATE INDEX ix_products_category      ON ecommerce.products (product_category_name);
CREATE INDEX ix_closed_deals_seller    ON marketing.closed_deals (seller_id);

-- Seguridad: habilitar Row Level Security (RLS) en todas las tablas expuestas
ALTER TABLE ecommerce.customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.geolocation ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.product_category_name_translations ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.sellers ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.order_payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.order_reviews ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketing.marketing_qualified_leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketing.closed_deals ENABLE ROW LEVEL SECURITY;
