import os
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
            Ajusta las variables y revisa tanto los porcentajes de riesgo como las recomendaciones de las reglas.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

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