"""Pestaña Dashboards: lista los tableros de Metabase con enlace público y los embebe."""

import streamlit as st
import streamlit.components.v1 as components

from nucleo.config import cargar
from nucleo.db import tableros_publicos
from nucleo.tablero_movil import ALTO_TABLERO_PX, aviso_girar_html, script_escalado

cfg = cargar()


@st.cache_data(ttl=60, show_spinner=False)
def _tableros() -> list[dict]:
    return tableros_publicos(cfg.dsn_metabase)


cab_izq, cab_der = st.columns([3, 2], vertical_alignment="center")
with cab_izq:
    st.markdown(
        """
        <div class="olist-kicker olist-kicker--bi">BI · Metabase</div>
        <h2 class="olist-section-title">Tableros del proyecto</h2>
        """,
        unsafe_allow_html=True,
    )
with cab_der:
    b1, b2 = st.columns(2)
    if b1.button("Preguntale a la IA", icon=":material/smart_toy:", type="primary", use_container_width=True):
        st.switch_page("vistas/asistente.py")
    b2.link_button("Editar en Metabase", "/collection/root", use_container_width=True)

st.markdown('<div class="olist-divider"></div>', unsafe_allow_html=True)

try:
    tableros = _tableros()
except Exception as exc:  # pragma: no cover
    st.error(f"No se pudo leer la lista de tableros de Metabase: {exc}")
    st.stop()

if not tableros:
    st.info(
        "Todavía no hay tableros publicados.\n\n"
        "**Para publicar uno (equipo):** entrá a *Editar en Metabase* con tu usuario, abrí el tablero → "
        "botón **Compartir** → **Crear enlace público**. Aparece acá automáticamente en un minuto."
    )
    st.stop()

nombres = [t["nombre"] for t in tableros]
elegido = st.segmented_control("Tablero", nombres, default=nombres[0], label_visibility="collapsed")
tablero = next(t for t in tableros if t["nombre"] == (elegido or nombres[0]))

if tablero["descripcion"]:
    st.caption(tablero["descripcion"])

izq, der = st.columns([4, 1], vertical_alignment="center")
with der:
    if st.button("Preguntar sobre este tablero", icon=":material/forum:", use_container_width=True):
        st.session_state["pregunta_sugerida"] = f"Sobre el tablero «{tablero['nombre']}»: "
        st.switch_page("vistas/asistente.py")

url_tablero = f"/public/dashboard/{tablero['uuid']}"
st.markdown(aviso_girar_html(url_tablero), unsafe_allow_html=True)
components.iframe(f"{url_tablero}#bordered=false&titled=true", height=ALTO_TABLERO_PX, scrolling=True)
components.html(script_escalado(), height=0, width=0)
