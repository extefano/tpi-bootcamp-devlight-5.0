-- Esquema OLTP en español: Brazilian E-Commerce by Olist + Marketing Funnel
-- Basado en https://github.com/mara/mara-olist-ecommerce-data
-- Nota: las PKs, FKs, índices y RLS se aplican después de la carga masiva (ver 02_constraints_and_indexes.sql).

DROP SCHEMA IF EXISTS ecommerce CASCADE;
CREATE SCHEMA ecommerce;

DROP SCHEMA IF EXISTS marketing CASCADE;
CREATE SCHEMA marketing;

-- ============================================================================
-- Esquema ecommerce (9 tablas principales)
-- ============================================================================

CREATE TABLE ecommerce.clientes (
    id_cliente            TEXT NOT NULL,
    id_cliente_unico      TEXT NOT NULL,
    prefijo_codigo_postal VARCHAR(5),
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE ecommerce.geolocalizacion (
    prefijo_codigo_postal VARCHAR(5),
    latitud               DOUBLE PRECISION,
    longitud              DOUBLE PRECISION,
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE ecommerce.traduccion_categorias_producto (
    nombre_categoria_portugues TEXT NOT NULL,
    nombre_categoria_ingles    TEXT NOT NULL,
    nombre_categoria           TEXT
);

CREATE TABLE ecommerce.productos (
    id_producto          TEXT NOT NULL,
    nombre_categoria     TEXT,
    longitud_nombre      INTEGER,
    longitud_descripcion INTEGER,
    cantidad_fotos       INTEGER,
    peso_g               INTEGER,
    largo_cm             INTEGER,
    alto_cm              INTEGER,
    ancho_cm             INTEGER
);

CREATE TABLE ecommerce.vendedores (
    id_vendedor           TEXT NOT NULL,
    prefijo_codigo_postal VARCHAR(5),
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE ecommerce.pedidos (
    id_pedido                   TEXT NOT NULL,
    id_cliente                  TEXT NOT NULL,
    estado_pedido               TEXT NOT NULL,
    fecha_compra                TIMESTAMP,
    fecha_aprobacion            TIMESTAMP WITH TIME ZONE,
    fecha_entrega_transportista TIMESTAMP WITH TIME ZONE,
    fecha_entrega_cliente       TIMESTAMP WITH TIME ZONE,
    fecha_entrega_estimada      TIMESTAMP WITH TIME ZONE
);

CREATE TABLE ecommerce.items_pedido (
    id_pedido          TEXT NOT NULL,
    id_item_pedido     INTEGER NOT NULL,
    id_producto        TEXT NOT NULL,
    id_vendedor        TEXT NOT NULL,
    fecha_limite_envio TIMESTAMP WITH TIME ZONE,
    precio             DOUBLE PRECISION,
    valor_flete        DOUBLE PRECISION
);

CREATE TABLE ecommerce.pagos_pedido (
    id_pedido      TEXT NOT NULL,
    secuencia_pago INTEGER NOT NULL,
    tipo_pago      TEXT,
    cuotas_pago    INTEGER,
    valor_pago     DOUBLE PRECISION
);

CREATE TABLE ecommerce.resenas_pedido (
    id_resena          TEXT NOT NULL,
    id_pedido          TEXT NOT NULL,
    puntaje            INTEGER,
    titulo_comentario  TEXT,
    mensaje_comentario TEXT,
    fecha_creacion     TIMESTAMP WITH TIME ZONE,
    fecha_respuesta    TIMESTAMP WITH TIME ZONE
);

-- ============================================================================
-- Esquema marketing (2 tablas del funnel de vendedores Olist)
-- ============================================================================

CREATE TABLE marketing.leads_calificados (
    id_mql                TEXT NOT NULL,
    fecha_primer_contacto DATE,
    id_landing_page       TEXT,
    origen                TEXT
);

CREATE TABLE marketing.acuerdos_cerrados (
    id_mql                     TEXT NOT NULL,
    id_vendedor                TEXT,
    id_sdr                     TEXT,
    id_sr                      TEXT,
    fecha_cierre               TIMESTAMP WITH TIME ZONE,
    segmento_negocio           TEXT,
    tipo_lead                  TEXT,
    perfil_comportamiento_lead TEXT,
    tiene_empresa              TEXT,
    tiene_gtin                 TEXT,
    stock_promedio             TEXT,
    tipo_negocio               TEXT,
    tamano_catalogo_declarado  DOUBLE PRECISION,
    ingreso_mensual_declarado  DOUBLE PRECISION
);
