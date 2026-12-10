-- ============================================================================
-- Inicialización del PostgreSQL Analítico (DW Medallion + DB interna Metabase)
-- Ejecutado automáticamente en el primer arranque del contenedor postgres-dw.
-- ============================================================================

-- 1. Base de datos interna para persistir dashboards y metadatos de Metabase
SELECT 'CREATE DATABASE metabase_app'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'metabase_app')\gexec

-- 2. Esquemas Medallion dentro de olist_dw
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- 3. Tablas crudas de Capa Bronze (espejo de las 9 tablas ecommerce de Supabase)
CREATE TABLE IF NOT EXISTS bronze.clientes (
    id_cliente            TEXT NOT NULL,
    id_cliente_unico      TEXT NOT NULL,
    prefijo_codigo_postal VARCHAR(5),
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE IF NOT EXISTS bronze.geolocalizacion (
    prefijo_codigo_postal VARCHAR(5),
    latitud               DOUBLE PRECISION,
    longitud              DOUBLE PRECISION,
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE IF NOT EXISTS bronze.traduccion_categorias_producto (
    nombre_categoria_portugues TEXT NOT NULL,
    nombre_categoria_ingles    TEXT NOT NULL,
    nombre_categoria           TEXT
);

CREATE TABLE IF NOT EXISTS bronze.productos (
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

CREATE TABLE IF NOT EXISTS bronze.vendedores (
    id_vendedor           TEXT NOT NULL,
    prefijo_codigo_postal VARCHAR(5),
    ciudad                TEXT,
    estado                VARCHAR(2)
);

CREATE TABLE IF NOT EXISTS bronze.pedidos (
    id_pedido                   TEXT NOT NULL,
    id_cliente                  TEXT NOT NULL,
    estado_pedido               TEXT NOT NULL,
    fecha_compra                TIMESTAMP,
    fecha_aprobacion            TIMESTAMP WITH TIME ZONE,
    fecha_entrega_transportista TIMESTAMP WITH TIME ZONE,
    fecha_entrega_cliente       TIMESTAMP WITH TIME ZONE,
    fecha_entrega_estimada      TIMESTAMP WITH TIME ZONE
);

CREATE TABLE IF NOT EXISTS bronze.items_pedido (
    id_pedido          TEXT NOT NULL,
    id_item_pedido     INTEGER NOT NULL,
    id_producto        TEXT NOT NULL,
    id_vendedor        TEXT NOT NULL,
    fecha_limite_envio TIMESTAMP WITH TIME ZONE,
    precio             DOUBLE PRECISION,
    valor_flete        DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS bronze.pagos_pedido (
    id_pedido      TEXT NOT NULL,
    secuencia_pago INTEGER NOT NULL,
    tipo_pago      TEXT,
    cuotas_pago    INTEGER,
    valor_pago     DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS bronze.resenas_pedido (
    id_resena          TEXT NOT NULL,
    id_pedido          TEXT NOT NULL,
    puntaje            INTEGER,
    titulo_comentario  TEXT,
    mensaje_comentario TEXT,
    fecha_creacion     TIMESTAMP WITH TIME ZONE,
    fecha_respuesta    TIMESTAMP WITH TIME ZONE
);
