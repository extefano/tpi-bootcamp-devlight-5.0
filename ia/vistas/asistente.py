"""Pestaña Asistente IA: chat de preguntas de negocio que responde con SQL de solo lectura sobre gold."""

import uuid

import pandas as pd
import streamlit as st

from nucleo.agente import Resultado, registrar, responder
from nucleo.config import cargar
from nucleo.limites import Limitador
from nucleo.llm import ClienteLLM

cfg = cargar()

SUGERIDAS = [
    "¿Cómo evolucionó la facturación mes a mes hasta julio de 2018?",
    "¿Cuál es la tasa de recompra de los clientes elegibles según si su primera entrega fue tardía?",
    "¿Las entregas tardías empeoran las reseñas?",
    "¿Qué 10 categorías facturan más y cuánto pesa el flete en cada una?",
    "¿Qué estados de clientes tienen mayor porcentaje de entregas tardías?",
    "¿Cuánto se vende por método de pago y rango de cuotas?",
]


@st.cache_resource
def _llm() -> ClienteLLM:
    return ClienteLLM(cfg.model_id, cfg.region)


@st.cache_resource
def _limitador() -> Limitador:
    return Limitador(cfg.preguntas_por_minuto, cfg.tope_diario)


st.session_state.setdefault("sesion_id", uuid.uuid4().hex)
st.session_state.setdefault("chat", [])


def _df(res: Resultado) -> pd.DataFrame:
    return pd.DataFrame(res.filas, columns=res.columnas)


def _mostrar(res: Resultado) -> None:
    if res.tipo == "aclaracion":
        st.info(res.respuesta, icon=":material/help:")
        return
    if res.tipo == "fuera_de_alcance":
        st.warning(res.respuesta, icon=":material/block:")
        return
    if res.tipo == "error":
        st.error(res.respuesta, icon=":material/error:")
        if res.errores_intermedios:
            with st.expander("Detalle técnico"):
                for e in res.errores_intermedios:
                    st.code(e, language=None)
        return

    st.markdown(res.respuesta)
    meta = [":material/verified_user: Consulta de solo lectura validada", f"{len(res.filas)} fila(s)", f"{res.segundos:.1f} s"]
    if res.truncado:
        meta.append("resultado recortado")
    if not res.respuesta_validada:
        meta.append("texto resumido automáticamente")
    st.caption(" · ".join(meta))
    if res.supuestos:
        st.caption("**Supuestos:** " + " · ".join(res.supuestos))

    df = _df(res)
    if res.grafico and not df.empty:
        g = res.grafico
        datos = df[[g["x"], *g["y"]]].set_index(g["x"])
        if g["tipo"] == "lineas":
            st.line_chart(datos, height=320)
        else:
            st.bar_chart(datos, height=320, horizontal=len(df) > 8)
    st.dataframe(df, hide_index=True, use_container_width=True)
    with st.expander("Ver SQL ejecutado"):
        st.code(res.sql or "", language="sql")
        if res.errores_intermedios:
            st.caption(f"La IA corrigió la consulta {len(res.errores_intermedios)} vez/veces antes de ejecutarla.")


cab_izq, cab_der = st.columns([4, 1], vertical_alignment="center")
with cab_izq:
    st.subheader("Asistente de datos")
    st.caption(
        "Preguntá en lenguaje natural sobre las ventas de Olist (2016–2018). "
        "Responde consultando el modelo **gold** en modo solo lectura y muestra siempre el SQL."
    )
with cab_der:
    if st.button("Volver a Dashboards", icon=":material/dashboard:", use_container_width=True):
        st.switch_page("vistas/dashboards.py")
    if st.session_state["chat"] and st.button("Nueva conversación", icon=":material/restart_alt:", use_container_width=True):
        st.session_state["chat"] = []
        st.rerun()

if not st.session_state["chat"]:
    st.markdown("**Probá con alguna de estas preguntas:**")
    cols = st.columns(2)
    for i, s in enumerate(SUGERIDAS):
        if cols[i % 2].button(s, key=f"sug_{i}", use_container_width=True):
            st.session_state["pendiente"] = s
            st.rerun()

for item in st.session_state["chat"]:
    with st.chat_message("user"):
        st.markdown(item.pregunta)
    with st.chat_message("assistant"):
        _mostrar(item)

prefill = st.session_state.pop("pregunta_sugerida", None)
if prefill:
    st.info(f"Escribí tu pregunta. Sugerencia: «{prefill}…»", icon=":material/lightbulb:")

pregunta = st.chat_input("Ej.: ¿qué región tiene más entregas tardías?", max_chars=400)
pregunta = pregunta or st.session_state.pop("pendiente", None)

if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)
    with st.chat_message("assistant"):
        ok, motivo = _limitador().permitir(st.session_state["sesion_id"])
        if not ok:
            st.warning(motivo)
        else:
            with st.spinner("Pensando la consulta, validándola y consultando los datos…"):
                try:
                    res = responder(pregunta, st.session_state["chat"], cfg, _llm())
                except Exception as exc:  # errores de red/Bedrock
                    res = Resultado(tipo="error", pregunta=pregunta, respuesta=f"El servicio de IA no respondió: {exc}")
            registrar(res, cfg)
            st.session_state["chat"].append(res)
            st.rerun()
