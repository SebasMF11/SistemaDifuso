import os

import matplotlib.pyplot as plt
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Diagnóstico Difuso de Planta",
    page_icon="🌿",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: var(--background-color) !important; }
    .hero {
        background: linear-gradient(135deg, #2e6f40 0%, #52945a 100%);
        padding: 2rem;
        border-radius: 18px;
        color: white;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 24px rgba(46, 111, 64, 0.25);
    }
    .hero-titulo { margin: 0; font-size: 2rem; font-weight: bold; }
    .hero-subtitulo { margin-top: 0.4rem; opacity: 0.95; font-size: 1rem; }
    div[data-testid="stForm"] {
        background: var(--secondary-background-color) !important;
        border-radius: 16px;
        padding: 1.8rem 2rem 1.2rem 2rem;
        border: 1px solid rgba(128, 128, 128, 0.25);
    }
    .seccion-titulo {
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--text-color) !important;
        margin: 1.2rem 0 0.6rem 0;
        padding-bottom: 0.3rem;
        border-bottom: 2px solid rgba(128, 128, 128, 0.25);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <div class="hero-titulo">🌿 Diagnóstico Difuso Avanzado</div>
        <div class="hero-subtitulo">
            Ajusta las variables y revisa tanto los porcentajes de riesgo como las funciones
            de membresía difusa detrás del diagnóstico.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Colores consistentes para los tres niveles típicos (bajo/medio/alto, etc.)
PALETA = ["#2e6f40", "#f2b134", "#c1121f"]

# Etiquetas bonitas para mostrar en las leyendas (el back usa nombres internos)
ETIQUETAS_ENTRADA = {
    "humedad_suelo": {"seco": "Seco", "optimo": "Óptimo", "encharcado": "Encharcado"},
    "danio_raiz": {"sana": "Sana", "moderado": "Moderado", "grave": "Grave"},
    "luz_exposicion": {"baja": "Baja", "moderada": "Moderada", "intensa": "Intensa"},
    "meses_sin_fertilizar": {"reciente": "Reciente", "moderado": "Moderado", "prolongado": "Prolongado"},
}
ETIQUETAS_SALIDA = {"bajo": "Bajo", "medio": "Medio", "alto": "Alto"}

TITULOS_ENTRADA = {
    "humedad_suelo": "💧 Humedad del suelo",
    "danio_raiz": "🪵 Daño en la raíz",
    "luz_exposicion": "☀️ Exposición a la luz",
    "meses_sin_fertilizar": "🧪 Meses sin fertilizar",
}
TITULOS_SALIDA = {
    "riesgo_pudricion": "🩺 Riesgo de pudrición",
    "riesgo_falta_agua": "🩺 Necesidad de agua",
    "riesgo_exceso_luz": "🩺 Exceso de luz",
    "deficiencia_nutrientes": "🩺 Deficiencia de nutrientes",
}


@st.cache_data(show_spinner=False, ttl=3600)
def obtener_funciones_membresia():
    """Trae del backend los universos y curvas de membresía (son estáticos)."""
    resp = requests.get(f"{API_URL}/funciones-membresia", timeout=10)
    resp.raise_for_status()
    return resp.json()


def graficar_membresia(universo, conjuntos, etiquetas, valor_actual=None, titulo=""):
    """
    Dibuja las curvas de membresía de una variable, al estilo de los ejemplos
    de scikit-fuzzy: una curva por conjunto difuso y, opcionalmente, una línea
    vertical marcando el valor de entrada actual sobre cada curva.
    """
    fig, ax = plt.subplots(figsize=(4.2, 2.6))

    for color, (nombre, curva) in zip(PALETA, conjuntos.items()):
        ax.plot(universo, curva, color=color, linewidth=2, label=etiquetas.get(nombre, nombre))

    if valor_actual is not None:
        ax.axvline(valor_actual, color="#555555", linewidth=1.2, linestyle="--")
        ax.plot(valor_actual, 0, marker="v", color="#555555", markersize=7, clip_on=False)

    ax.set_title(titulo, fontsize=10, fontweight="bold")
    ax.set_ylim(-0.05, 1.05)
    ax.set_xlim(min(universo), max(universo))
    ax.legend(fontsize=7, loc="upper right", framealpha=0.9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    return fig


with st.form("formulario_difuso"):
    st.markdown(
        '<div class="seccion-titulo">📊 Variables de Entrada</div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        humedad_suelo = st.slider(
            "💧 Humedad del suelo (%)",
            min_value=0.0,
            max_value=100.0,
            value=10.0,
            step=1.0,
        )

        luz_exposicion = st.slider(
            "☀️ Exposición a la luz (%)",
            min_value=0.0,
            max_value=100.0,
            value=90.0,
            step=1.0,
        )

    with col2:
        danio_raiz = st.slider(
            "🪵 Daño en la raíz (0 a 10)",
            min_value=0.0,
            max_value=10.0,
            value=2.0,
            step=0.5,
        )

        meses_sin_fertilizar = st.slider(
            "🧪 Meses sin fertilizar",
            min_value=0.0,
            max_value=12.0,
            value=8.0,
            step=0.5,
        )

    enviar = st.form_submit_button(
        "🔍 Calcular Diagnóstico",
        type="primary",
        use_container_width=True,
    )

# Funciones de membresía de las entradas: se muestran siempre, para que el
# usuario pueda ver cómo están definidos los conjuntos difusos incluso antes
# de calcular un diagnóstico.
try:
    funciones = obtener_funciones_membresia()
except requests.RequestException as error:
    funciones = None
    st.error(f"❌ No se pudieron cargar las funciones de membresía: {error}")

if funciones:
    st.markdown(
        '<div class="seccion-titulo">📐 Funciones de Membresía (Entradas)</div>',
        unsafe_allow_html=True,
    )

    valores_actuales = {
        "humedad_suelo": humedad_suelo,
        "danio_raiz": danio_raiz,
        "luz_exposicion": luz_exposicion,
        "meses_sin_fertilizar": meses_sin_fertilizar,
    }

    cols = st.columns(4)
    for col, (nombre, datos_var) in zip(cols, funciones["entradas"].items()):
        with col:
            fig = graficar_membresia(
                datos_var["universo"],
                datos_var["conjuntos"],
                ETIQUETAS_ENTRADA.get(nombre, {}),
                valor_actual=valores_actuales[nombre],
                titulo=TITULOS_ENTRADA.get(nombre, nombre),
            )
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

if enviar:
    payload = {
        "humedad_suelo": humedad_suelo,
        "danio_raiz": danio_raiz,
        "luz_exposicion": luz_exposicion,
        "meses_sin_fertilizar": meses_sin_fertilizar,
    }

    with st.spinner("Evaluando reglas y calculando inferencia..."):
        try:
            respuesta = requests.post(
                f"{API_URL}/diagnosticar",
                json=payload,
                timeout=10,
            )
            respuesta.raise_for_status()
            resultado = respuesta.json()
        except requests.RequestException as error:
            st.error(f"❌ No se pudo conectar con el backend: {error}")
            resultado = None

    if resultado:
        st.markdown(
            '<div class="seccion-titulo">🩺 Niveles de Riesgo Obtenidos</div>',
            unsafe_allow_html=True,
        )

        col_a, col_b = st.columns(2)

        with col_a:
            r_pudricion = resultado.get("riesgo_pudricion", 0)
            st.write(f"**Pudrición de Raíz:** {r_pudricion}%")
            st.progress(int(r_pudricion))

            r_falta_agua = resultado.get("riesgo_falta_agua", 0)
            st.write(f"**Necesidad de Agua:** {r_falta_agua}%")
            st.progress(int(r_falta_agua))

        with col_b:
            r_exceso_luz = resultado.get("riesgo_exceso_luz", 0)
            st.write(f"**Exceso de Luz:** {r_exceso_luz}%")
            st.progress(int(r_exceso_luz))

            r_deficiencia = resultado.get("deficiencia_nutrientes", 0)
            st.write(f"**Deficiencia de Nutrientes:** {r_deficiencia}%")
            st.progress(int(r_deficiencia))

        # Gráficas de las funciones de membresía de salida, con el valor
        # difuminado (crisp) resultante marcado sobre cada curva de riesgo.
        if funciones:
            st.markdown(
                '<div class="seccion-titulo">📐 Funciones de Membresía (Riesgos calculados)</div>',
                unsafe_allow_html=True,
            )

            valores_riesgo = {
                "riesgo_pudricion": r_pudricion,
                "riesgo_falta_agua": r_falta_agua,
                "riesgo_exceso_luz": r_exceso_luz,
                "deficiencia_nutrientes": r_deficiencia,
            }

            cols_salida = st.columns(4)
            for col, (nombre, datos_var) in zip(cols_salida, funciones["salidas"].items()):
                with col:
                    fig = graficar_membresia(
                        datos_var["universo"],
                        datos_var["conjuntos"],
                        ETIQUETAS_SALIDA,
                        valor_actual=valores_riesgo[nombre],
                        titulo=TITULOS_SALIDA.get(nombre, nombre),
                    )
                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)

        # Detalle de fuzzificación: qué tan "seco", "óptimo", etc. es cada entrada
        fuzzificacion = resultado.get("fuzzificacion")
        if fuzzificacion:
            with st.expander("🔬 Ver grados de pertenencia exactos por conjunto"):
                for nombre, grados in fuzzificacion.items():
                    texto = " · ".join(
                        f"{ETIQUETAS_ENTRADA.get(nombre, {}).get(k, k)}: {v:.2f}"
                        for k, v in grados.items()
                    )
                    st.write(f"**{TITULOS_ENTRADA.get(nombre, nombre)}** — {texto}")

        # Sección de mensajes explicativos
        mensajes = resultado.get("mensajes", [])

        st.markdown(
            '<div class="seccion-titulo">💬 Recomendaciones y Alertas Activas</div>',
            unsafe_allow_html=True,
        )

        if mensajes:
            for mensaje in mensajes:
                st.warning(mensaje)
        else:
            st.success("✅ La planta se encuentra en condiciones equilibradas. ¡No hay alertas activas!")