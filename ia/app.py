"""Portal Olist Analytics: pestañas Dashboards (Metabase público) y Asistente IA.

Se sirve detrás de Caddy (contraseña única) en /portal/.
"""

import streamlit as st

st.set_page_config(page_title="Olist Analytics", page_icon=":material/insights:", layout="wide")

paginas = [
    st.Page("vistas/dashboards.py", title="Dashboards", icon=":material/dashboard:", default=True),
    st.Page("vistas/asistente.py", title="Asistente IA", icon=":material/smart_toy:"),
]
st.navigation(paginas, position="top").run()
