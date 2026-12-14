"""Portal Olist Analytics: pestañas Dashboards (Metabase público) y Asistente IA.

Se sirve detrás de Caddy en /portal/ con login integrado en Streamlit y cookie de sesión.
"""

import streamlit as st

from nucleo.auth import exigir_login, render_sidebar_sesion
from nucleo.estilos import aplicar_tema

st.set_page_config(
    page_title="Olist Analytics",
    page_icon=":material/insights:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

exigir_login()
aplicar_tema("app")
render_sidebar_sesion()

paginas = [
    st.Page("vistas/dashboards.py", title="Dashboards", icon=":material/dashboard:", default=True),
    st.Page("vistas/asistente.py", title="Asistente IA", icon=":material/smart_toy:"),
]
st.navigation(paginas, position="top").run()
