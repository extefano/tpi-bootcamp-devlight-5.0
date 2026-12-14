"""Autenticación del portal dentro de Streamlit con sesión persistente por cookie firmada.

Reutiliza las mismas variables de entorno que Caddy (PORTAL_USER y PORTAL_PASSWORD_HASH,
hash bcrypt) para no exigir cambios en el `.env` ya desplegado.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass

import bcrypt
import streamlit as st
import streamlit.components.v1 as components

COOKIE_NAME = "olist_portal_session"
_SESSION_USER = "_portal_auth_user"
_SESSION_PENDING_COOKIE = "_portal_pending_cookie"
_SESSION_CLEAR_COOKIE = "_portal_clear_cookie"
_SESSION_LOGGED_OUT = "_portal_logged_out"


@dataclass(frozen=True)
class AuthConfig:
    usuario: str
    password_hash: str
    secret: bytes
    ttl_dias: int
    deshabilitado: bool


def cargar_auth_config() -> AuthConfig:
    usuario = os.environ.get("PORTAL_USER", "olist").strip() or "olist"
    password_hash = os.environ.get("PORTAL_PASSWORD_HASH", "").strip()
    deshabilitado = os.environ.get("PORTAL_AUTH_DISABLED", "").strip().lower() in {"1", "true", "yes"}
    try:
        ttl_dias = max(1, int(os.environ.get("PORTAL_SESSION_TTL_DAYS", "30")))
    except ValueError:
        ttl_dias = 30

    secret_env = os.environ.get("PORTAL_SESSION_SECRET", "").strip()
    if secret_env:
        secret = hashlib.sha256(secret_env.encode("utf-8")).digest()
    else:
        semilla = f"olist-portal-session:{usuario}:{password_hash}:{os.environ.get('IA_DB_PASSWORD', '')}"
        secret = hashlib.sha256(semilla.encode("utf-8")).digest()

    return AuthConfig(
        usuario=usuario,
        password_hash=password_hash,
        secret=secret,
        ttl_dias=ttl_dias,
        deshabilitado=deshabilitado,
    )


def verificar_credenciales(usuario: str, clave: str, cfg: AuthConfig) -> bool:
    if not cfg.password_hash or not clave:
        return False
    usuario_ok = hmac.compare_digest(usuario.strip(), cfg.usuario)
    try:
        clave_ok = bcrypt.checkpw(clave.encode("utf-8"), cfg.password_hash.encode("utf-8"))
    except ValueError:
        clave_ok = False
    return usuario_ok and clave_ok


def crear_token(usuario: str, secret: bytes, ttl_segundos: int, ahora: int | None = None) -> str:
    ts = int(time.time()) if ahora is None else int(ahora)
    payload = json.dumps({"u": usuario, "exp": ts + int(ttl_segundos)}, separators=(",", ":"), sort_keys=True)
    payload_b64 = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")
    firma = hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{firma}"


def validar_token(token: str | None, usuario_esperado: str, secret: bytes, ahora: int | None = None) -> bool:
    if not token or "." not in token:
        return False
    partes = token.split(".")
    if len(partes) != 2:
        return False
    payload_b64, firma = partes
    esperada = hmac.new(secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(firma, esperada):
        return False

    try:
        padding = "=" * (-len(payload_b64) % 4)
        datos = json.loads(base64.urlsafe_b64decode(payload_b64 + padding).decode("utf-8"))
        usuario = str(datos.get("u", ""))
        exp = int(datos.get("exp", 0))
    except (ValueError, TypeError):
        return False

    ts = int(time.time()) if ahora is None else int(ahora)
    return hmac.compare_digest(usuario, usuario_esperado) and exp > ts


def _leer_cookie() -> str | None:
    ctx = getattr(st, "context", None)
    cookies = getattr(ctx, "cookies", None)
    if cookies is None:
        return None
    val = cookies.get(COOKIE_NAME)
    return str(val) if val else None


def _inyectar_cookie(valor: str, max_age: int | None) -> None:
    """Escribe o elimina la cookie de sesión en el navegador sin dependencias externas."""
    if max_age is None:
        max_age_js = '""'
    else:
        max_age_js = json.dumps(f"; Max-Age={int(max_age)}")

    js = f"""
    <script>
    (function() {{
        try {{
            var isHttps = window.parent.location.protocol === "https:";
            var secure = isHttps ? "; Secure" : "";
            window.parent.document.cookie =
                {json.dumps(f"{COOKIE_NAME}=")} + encodeURIComponent({json.dumps(valor)}) +
                "; Path=/" + {max_age_js} + "; SameSite=Lax" + secure;
        }} catch (e) {{}}
    }})();
    </script>
    """
    components.html(js, height=0, width=0)


def _sincronizar_cookies_pendientes() -> None:
    pendiente = st.session_state.pop(_SESSION_PENDING_COOKIE, None)
    if pendiente is not None:
        token, max_age = pendiente
        _inyectar_cookie(token, max_age)

    if st.session_state.pop(_SESSION_CLEAR_COOKIE, False):
        _inyectar_cookie("", 0)


def cerrar_sesion() -> None:
    st.session_state.pop(_SESSION_USER, None)
    st.session_state.pop(_SESSION_PENDING_COOKIE, None)
    st.session_state[_SESSION_LOGGED_OUT] = True
    st.session_state[_SESSION_CLEAR_COOKIE] = True
    st.rerun()


def render_sidebar_sesion(cfg: AuthConfig | None = None) -> None:
    """Muestra usuario activo y botón para cerrar sesión en la barra lateral colapsada."""
    cfg = cfg or cargar_auth_config()
    if cfg.deshabilitado:
        return
    usuario = st.session_state.get(_SESSION_USER)
    if not usuario:
        return
    with st.sidebar:
        st.caption(f":material/account_circle: Sesión iniciada como **{usuario}**")
        if st.button("Cerrar sesión", icon=":material/logout:", use_container_width=True):
            cerrar_sesion()


def exigir_login(cfg: AuthConfig | None = None) -> bool:
    """Verifica la sesión o renderiza el formulario de login. Devuelve True si está autenticado."""
    cfg = cfg or cargar_auth_config()
    if cfg.deshabilitado:
        return True

    _sincronizar_cookies_pendientes()

    if not cfg.password_hash:
        st.error(
            "El portal no tiene configurada `PORTAL_PASSWORD_HASH` en el entorno. "
            "Definila en `infra/docker/.env` (o usá `PORTAL_AUTH_DISABLED=true` solo en desarrollo local)."
        )
        st.stop()

    if st.session_state.get(_SESSION_USER) == cfg.usuario:
        return True

    if not st.session_state.get(_SESSION_LOGGED_OUT):
        token = _leer_cookie()
        if validar_token(token, cfg.usuario, cfg.secret):
            st.session_state[_SESSION_USER] = cfg.usuario
            return True

    _render_pantalla_login(cfg)
    st.stop()


def _render_pantalla_login(cfg: AuthConfig) -> None:
    from nucleo.estilos import aplicar_tema, cargar_logo_data_uri

    aplicar_tema("login")

    st.markdown(
        """
        <div class="portal-login-header">
            <div class="portal-login-badge">Bootcamp 5.0 · Grupo 10</div>
            <h1>Olist <span>Analytics</span></h1>
            <p>Iniciá sesión para acceder a los dashboards y al Asistente IA</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, centro, _ = st.columns([1.2, 1.4, 1.2])
    with centro:
        with st.form("portal_login_form", border=True):
            usuario = st.text_input("Usuario", value=cfg.usuario, autocomplete="username")
            clave = st.text_input("Contraseña", type="password", autocomplete="current-password")
            recordar = st.checkbox(
                f"Mantener sesión iniciada ({cfg.ttl_dias} días)",
                value=True,
            )
            enviado = st.form_submit_button("Ingresar", type="primary", use_container_width=True)

            if enviado:
                if verificar_credenciales(usuario, clave, cfg):
                    ttl_s = cfg.ttl_dias * 86400
                    token = crear_token(cfg.usuario, cfg.secret, ttl_s)
                    st.session_state[_SESSION_USER] = cfg.usuario
                    st.session_state.pop(_SESSION_LOGGED_OUT, None)
                    st.session_state[_SESSION_PENDING_COOKIE] = (token, ttl_s if recordar else None)
                    st.rerun()
                else:
                    st.error("Usuario o contraseña incorrectos.")

        logo_devlights = cargar_logo_data_uri("devlights.png")
        logo_aws = cargar_logo_data_uri("aws.png")
        if logo_devlights or logo_aws:
            partes: list[str] = []
            if logo_devlights:
                partes.append(f'<img src="{logo_devlights}" alt="Devlights" />')
            if logo_devlights and logo_aws:
                partes.append('<span class="portal-login-footer-sep"></span>')
            if logo_aws:
                partes.append(f'<img src="{logo_aws}" alt="AWS" />')
            st.markdown(
                f'<div class="portal-login-footer">{"".join(partes)}</div>',
                unsafe_allow_html=True,
            )
