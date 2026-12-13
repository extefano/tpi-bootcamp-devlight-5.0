"""Tests de autenticación del portal y cookies firmadas."""

import bcrypt

from nucleo.auth import (
    AuthConfig,
    cargar_auth_config,
    crear_token,
    validar_token,
    verificar_credenciales,
)


def _cfg(clave: str = "secreto-olist-2026", usuario: str = "olist", prefix: bytes = b"2b") -> AuthConfig:
    hashed = bcrypt.hashpw(clave.encode("utf-8"), bcrypt.gensalt(rounds=4, prefix=prefix)).decode("ascii")
    return AuthConfig(
        usuario=usuario,
        password_hash=hashed,
        secret=b"clave-secreta-de-prueba-32-bytes",
        ttl_dias=30,
        deshabilitado=False,
    )


def test_verificar_credenciales_ok_y_formato_caddy_2a():
    cfg_2b = _cfg("mi-clave", prefix=b"2b")
    assert verificar_credenciales("olist", "mi-clave", cfg_2b) is True
    assert verificar_credenciales("  olist  ", "mi-clave", cfg_2b) is True

    # Caddy genera hashes con prefijo $2a$; bcrypt en Python debe aceptarlos sin cambios
    cfg_2a = _cfg("mi-clave-caddy", prefix=b"2a")
    assert cfg_2a.password_hash.startswith("$2a$")
    assert verificar_credenciales("olist", "mi-clave-caddy", cfg_2a) is True


def test_verificar_credenciales_rechaza_invalidas():
    cfg = _cfg("clave-correcta")
    assert verificar_credenciales("olist", "clave-mal", cfg) is False
    assert verificar_credenciales("otro", "clave-correcta", cfg) is False
    assert verificar_credenciales("olist", "", cfg) is False
    assert verificar_credenciales("olist", "x" * 100, cfg) is False

    cfg_roto = AuthConfig(
        usuario="olist",
        password_hash="no-es-un-hash-bcrypt",
        secret=b"sec",
        ttl_dias=30,
        deshabilitado=False,
    )
    assert verificar_credenciales("olist", "cualquiera", cfg_roto) is False


def test_token_valido_y_expiracion():
    secret = b"secreto-hmac"
    token = crear_token("olist", secret, ttl_segundos=3600, ahora=1_700_000_000)

    assert validar_token(token, "olist", secret, ahora=1_700_000_100) is True
    assert validar_token(token, "olist", secret, ahora=1_700_003_599) is True
    assert validar_token(token, "olist", secret, ahora=1_700_003_600) is False
    assert validar_token(token, "otro", secret, ahora=1_700_000_100) is False
    assert validar_token(token, "olist", b"otro-secreto", ahora=1_700_000_100) is False


def test_token_manipulado_o_malformado():
    secret = b"secreto-hmac"
    token = crear_token("olist", secret, ttl_segundos=3600, ahora=1_700_000_000)
    payload, firma = token.split(".")

    assert validar_token(f"{payload}X.{firma}", "olist", secret, ahora=1_700_000_100) is False
    assert validar_token(f"{payload}.{firma[:-1]}0", "olist", secret, ahora=1_700_000_100) is False
    assert validar_token(None, "olist", secret) is False
    assert validar_token("", "olist", secret) is False
    assert validar_token("sin-punto", "olist", secret) is False
    assert validar_token("a.b.c", "olist", secret) is False


def test_cargar_auth_config_desde_entorno(monkeypatch):
    monkeypatch.setenv("PORTAL_USER", "equipo")
    monkeypatch.setenv("PORTAL_PASSWORD_HASH", "$2a$14$dummyhash")
    monkeypatch.setenv("PORTAL_SESSION_TTL_DAYS", "15")
    monkeypatch.setenv("PORTAL_AUTH_DISABLED", "false")

    cfg = cargar_auth_config()
    assert cfg.usuario == "equipo"
    assert cfg.password_hash == "$2a$14$dummyhash"
    assert cfg.ttl_dias == 15
    assert cfg.deshabilitado is False
