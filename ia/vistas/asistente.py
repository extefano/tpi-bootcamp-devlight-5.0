"""Pestaña Asistente IA: chat de preguntas de negocio que responde con SQL de solo lectura sobre gold."""

import uuid

import pandas as pd
import streamlit as st

from nucleo.agente import Resultado, obtener_cache, registrar, responder
from nucleo.config import cargar
from nucleo.estilos import colores_para_series, html_pensando_ia
from nucleo.limites import Limitador
from nucleo.llm import ClienteLLM
from nucleo.transcripcion import ErrorTranscripcion, TranscriptorAudio, huella_audio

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
def _transcriptor() -> TranscriptorAudio:
    return TranscriptorAudio(cfg.region, cfg.transcribe_idioma)


@st.cache_resource
def _limitador() -> Limitador:
    return Limitador(cfg.preguntas_por_minuto, cfg.tope_diario)


st.session_state.setdefault("sesion_id", uuid.uuid4().hex)
st.session_state.setdefault("chat", [])
st.session_state.setdefault("audio_turno", 0)
st.session_state.setdefault("ultimo_audio_hash", "")


def _df(res: Resultado) -> pd.DataFrame:
    return pd.DataFrame(res.filas, columns=res.columnas)


def _datos_grafico(df: pd.DataFrame, g: dict) -> pd.DataFrame | None:
    """Prepara los datos del gráfico: una sola métrica si las escalas difieren mucho y,
    si el eje X se repite por una segunda categoría, una serie por cada valor de esa categoría."""
    x, ys = g["x"], list(g["y"])
    if len(ys) == 2:
        a, b = (df[c].abs().max() or 0 for c in ys)
        if min(a, b) == 0 or max(a, b) / min(a, b) > 20:
            ys = ys[:1]
    if df[x].duplicated().any():
        otras = [
            c for c in df.columns
            if c not in (x, *g["y"]) and (pd.api.types.is_bool_dtype(df[c]) or not pd.api.types.is_numeric_dtype(df[c]))
        ]
        if not otras:
            return None
        serie = otras[0]
        tabla = df.pivot_table(index=x, columns=serie, values=ys[0], aggfunc="first")
        tabla.columns = [f"{serie}={c}" for c in tabla.columns]
        return tabla
    return df[[x, *ys]].set_index(x)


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
    pills = [
        '<span class="olist-pill olist-pill--ok">✓ Consulta de solo lectura validada</span>',
        f'<span class="olist-pill olist-pill--neutral">{len(res.filas)} fila(s)</span>',
        f'<span class="olist-pill olist-pill--neutral">{res.segundos:.1f} s</span>',
    ]
    if res.desde_cache:
        pills.append('<span class="olist-pill olist-pill--ia">⚡ desde caché</span>')
    if res.truncado:
        pills.append('<span class="olist-pill olist-pill--warn">resultado recortado</span>')
    if not res.respuesta_validada:
        pills.append('<span class="olist-pill olist-pill--warn">texto resumido automáticamente</span>')
    st.markdown(f'<div class="olist-meta-row">{"".join(pills)}</div>', unsafe_allow_html=True)
    if res.supuestos:
        st.caption("**Supuestos:** " + " · ".join(res.supuestos))

    df = _df(res)
    if res.grafico and not df.empty:
        datos = _datos_grafico(df, res.grafico)
        if datos is not None:
            colores = colores_para_series(len(datos.columns))
            if res.grafico["tipo"] == "lineas":
                st.line_chart(datos, height=320, color=colores)
            else:
                st.bar_chart(datos, height=320, horizontal=len(datos) > 8, color=colores)
    st.dataframe(df, hide_index=True, use_container_width=True)
    with st.expander("Ver SQL ejecutado"):
        st.code(res.sql or "", language="sql")
        if res.errores_intermedios:
            st.caption(f"La IA corrigió la consulta {len(res.errores_intermedios)} vez/veces antes de ejecutarla.")


cab_izq, cab_der = st.columns([3.5, 1.3], vertical_alignment="center")
with cab_izq:
    st.markdown(
        """
        <div class="olist-kicker olist-kicker--ia">Asistente IA · Amazon Bedrock</div>
        <h2 class="olist-section-title">Asistente de datos</h2>
        <p class="olist-section-sub">
            Preguntá en lenguaje natural sobre las ventas de Olist (2016–2018).
            Responde consultando el modelo <strong>gold</strong> en modo solo lectura y muestra siempre el SQL.
        </p>
        """,
        unsafe_allow_html=True,
    )
with cab_der:
    if st.button("Volver a Dashboards", icon=":material/dashboard:", use_container_width=True):
        st.switch_page("vistas/dashboards.py")
    if st.session_state["chat"] and st.button("Nueva conversación", icon=":material/restart_alt:", use_container_width=True):
        st.session_state["chat"] = []
        st.rerun()

st.markdown('<div class="olist-divider olist-divider--ia"></div>', unsafe_allow_html=True)

if not st.session_state["chat"]:
    st.markdown('<p class="olist-sugeridas-titulo">Probá con alguna de estas preguntas</p>', unsafe_allow_html=True)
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

error_audio = st.session_state.pop("error_audio", None)
if error_audio:
    st.warning(error_audio, icon=":material/mic_off:")

audio = st.audio_input(
    "Preguntar por voz (español)",
    key=f"audio_pregunta_{st.session_state['audio_turno']}",
    help="Grabá tu pregunta y al detener la grabación se transcribe y envía automáticamente.",
)

pregunta = st.chat_input("Ej.: ¿qué región tiene más entregas tardías?", max_chars=400)
pregunta = pregunta or st.session_state.pop("pendiente", None)
cupo_validado = False

if not pregunta and audio is not None:
    audio_bytes = audio.getvalue()
    huella = huella_audio(audio_bytes)
    if huella != st.session_state["ultimo_audio_hash"]:
        st.session_state["ultimo_audio_hash"] = huella
        st.session_state["audio_turno"] += 1
        ok, motivo = _limitador().permitir(st.session_state["sesion_id"])
        if not ok:
            st.session_state["error_audio"] = motivo
            st.rerun()
        estado_voz = st.empty()
        estado_voz.markdown(
            html_pensando_ia(("Transcribiendo tu pregunta de voz…",)),
            unsafe_allow_html=True,
        )
        try:
            pregunta = _transcriptor().transcribir(audio_bytes)
            cupo_validado = True
        except ErrorTranscripcion as exc:
            st.session_state["error_audio"] = str(exc)
            st.rerun()
        finally:
            estado_voz.empty()

if pregunta:
    with st.chat_message("user"):
        st.markdown(pregunta)
    with st.chat_message("assistant"):
        en_cache = not st.session_state["chat"] and obtener_cache(pregunta) is not None
        ok, motivo = (
            (True, "")
            if (en_cache or cupo_validado)
            else _limitador().permitir(st.session_state["sesion_id"])
        )
        if not ok:
            st.warning(motivo)
        else:
            etapas = ("Recuperando respuesta validada desde caché…",) if en_cache else None
            estado = st.empty()
            estado.markdown(html_pensando_ia(etapas), unsafe_allow_html=True)
            try:
                res = responder(pregunta, st.session_state["chat"], cfg, _llm())
            except Exception as exc:  # errores de red/Bedrock
                res = Resultado(tipo="error", pregunta=pregunta, respuesta=f"El servicio de IA no respondió: {exc}")
            finally:
                estado.empty()
            registrar(res, cfg)
            st.session_state["chat"].append(res)
            st.rerun()
