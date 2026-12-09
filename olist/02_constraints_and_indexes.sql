-- Primary Keys, Foreign Keys, índices y RLS para Olist en español (ejecutar después del COPY masivo)

-- Primary Keys
ALTER TABLE ecommerce.clientes
    ADD CONSTRAINT pk_clientes PRIMARY KEY (id_cliente);

ALTER TABLE ecommerce.traduccion_categorias_producto
    ADD CONSTRAINT pk_traduccion_categorias_producto PRIMARY KEY (nombre_categoria_portugues);

ALTER TABLE ecommerce.productos
    ADD CONSTRAINT pk_productos PRIMARY KEY (id_producto);

ALTER TABLE ecommerce.vendedores
    ADD CONSTRAINT pk_vendedores PRIMARY KEY (id_vendedor);

ALTER TABLE ecommerce.pedidos
    ADD CONSTRAINT pk_pedidos PRIMARY KEY (id_pedido);

ALTER TABLE ecommerce.items_pedido
    ADD CONSTRAINT pk_items_pedido PRIMARY KEY (id_pedido, id_item_pedido);

ALTER TABLE ecommerce.pagos_pedido
    ADD CONSTRAINT pk_pagos_pedido PRIMARY KEY (id_pedido, secuencia_pago);

ALTER TABLE ecommerce.resenas_pedido
    ADD CONSTRAINT pk_resenas_pedido PRIMARY KEY (id_resena, id_pedido);

ALTER TABLE marketing.leads_calificados
    ADD CONSTRAINT pk_leads_calificados PRIMARY KEY (id_mql);

ALTER TABLE marketing.acuerdos_cerrados
    ADD CONSTRAINT pk_acuerdos_cerrados PRIMARY KEY (id_mql);

-- Foreign Keys verificadas contra los CSVs crudos
-- Nota: productos.nombre_categoria NO lleva FK estricta porque 2 categorías
-- ('pc_gamer', 'portatiles_cocina_y_procesadores_alimentos') faltan en el CSV de traducción.
-- Nota: acuerdos_cerrados.id_vendedor NO lleva FK estricta porque 462 leads cerrados no tienen ventas en vendedores.

ALTER TABLE ecommerce.pedidos
    ADD CONSTRAINT fk_pedidos_cliente FOREIGN KEY (id_cliente)
        REFERENCES ecommerce.clientes (id_cliente);

ALTER TABLE ecommerce.items_pedido
    ADD CONSTRAINT fk_items_pedido_pedido FOREIGN KEY (id_pedido)
        REFERENCES ecommerce.pedidos (id_pedido);

ALTER TABLE ecommerce.items_pedido
    ADD CONSTRAINT fk_items_pedido_producto FOREIGN KEY (id_producto)
        REFERENCES ecommerce.productos (id_producto);

ALTER TABLE ecommerce.items_pedido
    ADD CONSTRAINT fk_items_pedido_vendedor FOREIGN KEY (id_vendedor)
        REFERENCES ecommerce.vendedores (id_vendedor);

ALTER TABLE ecommerce.pagos_pedido
    ADD CONSTRAINT fk_pagos_pedido_pedido FOREIGN KEY (id_pedido)
        REFERENCES ecommerce.pedidos (id_pedido);

ALTER TABLE ecommerce.resenas_pedido
    ADD CONSTRAINT fk_resenas_pedido_pedido FOREIGN KEY (id_pedido)
        REFERENCES ecommerce.pedidos (id_pedido);

ALTER TABLE marketing.acuerdos_cerrados
    ADD CONSTRAINT fk_acuerdos_cerrados_mql FOREIGN KEY (id_mql)
        REFERENCES marketing.leads_calificados (id_mql);

-- Índices para JOINs y consultas analíticas (Metabase / SQL)
CREATE INDEX ix_clientes_id_unico             ON ecommerce.clientes (id_cliente_unico);
CREATE INDEX ix_clientes_codigo_postal        ON ecommerce.clientes (prefijo_codigo_postal);
CREATE INDEX ix_vendedores_codigo_postal      ON ecommerce.vendedores (prefijo_codigo_postal);
CREATE INDEX ix_geolocalizacion_codigo_postal ON ecommerce.geolocalizacion (prefijo_codigo_postal);
CREATE INDEX ix_pedidos_cliente               ON ecommerce.pedidos (id_cliente);
CREATE INDEX ix_pedidos_fecha_compra          ON ecommerce.pedidos (fecha_compra);
CREATE INDEX ix_pedidos_estado                ON ecommerce.pedidos (estado_pedido);
CREATE INDEX ix_items_pedido_producto         ON ecommerce.items_pedido (id_producto);
CREATE INDEX ix_items_pedido_vendedor         ON ecommerce.items_pedido (id_vendedor);
CREATE INDEX ix_pagos_pedido_pedido           ON ecommerce.pagos_pedido (id_pedido);
CREATE INDEX ix_resenas_pedido_pedido         ON ecommerce.resenas_pedido (id_pedido);
CREATE INDEX ix_productos_categoria           ON ecommerce.productos (nombre_categoria);
CREATE INDEX ix_acuerdos_cerrados_vendedor    ON marketing.acuerdos_cerrados (id_vendedor);

-- Seguridad: habilitar Row Level Security (RLS) en todas las tablas expuestas
ALTER TABLE ecommerce.clientes ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.geolocalizacion ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.traduccion_categorias_producto ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.productos ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.vendedores ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.pedidos ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.items_pedido ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.pagos_pedido ENABLE ROW LEVEL SECURITY;
ALTER TABLE ecommerce.resenas_pedido ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketing.leads_calificados ENABLE ROW LEVEL SECURITY;
ALTER TABLE marketing.acuerdos_cerrados ENABLE ROW LEVEL SECURITY;
