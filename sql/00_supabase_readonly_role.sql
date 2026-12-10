-- ============================================================================
-- Rol de solo lectura para extracción Bronze desde Supabase (AWS Lambda)
-- Ejecutar en Supabase -> SQL Editor (con rol postgres)
-- IMPORTANTE: reemplazar '<CAMBIAR_PASSWORD_SEGURA>' antes de ejecutar.
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'olist_ro') THEN
        CREATE ROLE olist_ro LOGIN PASSWORD '<CAMBIAR_PASSWORD_SEGURA>';
    END IF;
END
$$;

-- Seguridad mínima: sin permisos de creación en public
REVOKE CREATE ON SCHEMA public FROM olist_ro;

-- Permisos de solo lectura sobre el esquema ecommerce (9 tablas B2C)
GRANT USAGE ON SCHEMA ecommerce TO olist_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA ecommerce TO olist_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA ecommerce GRANT SELECT ON TABLES TO olist_ro;

-- Políticas RLS explícitas de solo lectura para olist_ro
-- (Todas las tablas tienen RLS habilitado sin políticas públicas)
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'clientes',
        'geolocalizacion',
        'traduccion_categorias_producto',
        'productos',
        'vendedores',
        'pedidos',
        'items_pedido',
        'pagos_pedido',
        'resenas_pedido'
    ]
    LOOP
        EXECUTE format('DROP POLICY IF EXISTS allow_olist_ro_select ON ecommerce.%I;', tbl);
        EXECUTE format(
            'CREATE POLICY allow_olist_ro_select ON ecommerce.%I FOR SELECT TO olist_ro USING (true);',
            tbl
        );
    END LOOP;
END
$$;

-- ============================================================================
-- OPCIONAL (solo si en el futuro se habilita INCLUDE_MARKETING=true)
-- ============================================================================
-- GRANT USAGE ON SCHEMA marketing TO olist_ro;
-- GRANT SELECT ON ALL TABLES IN SCHEMA marketing TO olist_ro;
-- CREATE POLICY allow_olist_ro_select ON marketing.leads_calificados FOR SELECT TO olist_ro USING (true);
-- CREATE POLICY allow_olist_ro_select ON marketing.acuerdos_cerrados FOR SELECT TO olist_ro USING (true);

-- Verificación rápida (opcional):
-- SELECT tablename, policyname, roles, cmd FROM pg_policies WHERE schemaname = 'ecommerce' ORDER BY tablename;
