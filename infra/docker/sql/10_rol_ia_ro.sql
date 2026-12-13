-- ============================================================================
-- Rol de SOLO LECTURA para el Asistente IA (issue #12). Idempotente.
-- Primera capa de defensa: aunque la IA generara un DELETE, Postgres lo rechaza.
--
-- Ejecutar (en la EC2, desde infra/docker):
--   docker exec -i olist-postgres-dw psql -U olist_dw -d olist_dw \
--     -v ia_password="$IA_DB_PASSWORD" -f - < sql/10_rol_ia_ro.sql
-- ============================================================================
\set ON_ERROR_STOP on

SELECT format('CREATE ROLE ia_ro LOGIN PASSWORD %L', :'ia_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ia_ro') \gexec

ALTER ROLE ia_ro WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE CONNECTION LIMIT 8 PASSWORD :'ia_password';
ALTER ROLE ia_ro SET default_transaction_read_only = on;
ALTER ROLE ia_ro SET statement_timeout = '15s';
ALTER ROLE ia_ro SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE ia_ro SET search_path = gold;
ALTER ROLE ia_ro SET work_mem = '16MB';

-- Lectura de gold vía gold_ro (step3_transform_gold.py re-otorga los permisos en cada corrida)
GRANT gold_ro TO ia_ro;
REVOKE ALL ON SCHEMA bronze, silver FROM ia_ro;

-- Lectura mínima en la base interna de Metabase: solo la lista de tableros públicos
\connect metabase_app
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM ia_ro;
GRANT SELECT (id, name, description, public_uuid, archived) ON report_dashboard TO ia_ro;
