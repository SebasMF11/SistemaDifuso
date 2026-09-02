import numpy as np
import skfuzzy as fuzz
from fastapi import FastAPI
from pydantic import BaseModel
from skfuzzy import control as ctrl

app = FastAPI()

# DEFINICIÓN DE VARIABLES DIFUSAS

humedad_suelo = ctrl.Antecedent(np.arange(0, 101, 1), "humedad_suelo")
danio_raiz = ctrl.Antecedent(np.arange(0, 11, 1), "danio_raiz")
luz_exposicion = ctrl.Antecedent(np.arange(0, 101, 1), "luz_exposicion")
meses_sin_fertilizar = ctrl.Antecedent(np.arange(0, 13, 1), "meses_sin_fertilizar")

riesgo_pudricion = ctrl.Consequent(np.arange(0, 101, 1), "riesgo_pudricion")
riesgo_falta_agua = ctrl.Consequent(np.arange(0, 101, 1), "riesgo_falta_agua")
riesgo_exceso_luz = ctrl.Consequent(np.arange(0, 101, 1), "riesgo_exceso_luz")
deficiencia_nutrientes = ctrl.Consequent(np.arange(0, 101, 1), "deficiencia_nutrientes")

# FUNCIONES DE MEMBRESÍA

humedad_suelo["seco"] = fuzz.trimf(humedad_suelo.universe, [0, 0, 40])
humedad_suelo["optimo"] = fuzz.trimf(humedad_suelo.universe, [25, 50, 75])
humedad_suelo["encharcado"] = fuzz.trimf(humedad_suelo.universe, [60, 100, 100])

danio_raiz["sana"] = fuzz.trimf(danio_raiz.universe, [0, 0, 4])
danio_raiz["moderado"] = fuzz.trimf(danio_raiz.universe, [2, 5, 8])
danio_raiz["grave"] = fuzz.trimf(danio_raiz.universe, [6, 10, 10])

luz_exposicion["baja"] = fuzz.trimf(luz_exposicion.universe, [0, 0, 40])
luz_exposicion["moderada"] = fuzz.trimf(luz_exposicion.universe, [25, 50, 75])
luz_exposicion["intensa"] = fuzz.trimf(luz_exposicion.universe, [60, 100, 100])

meses_sin_fertilizar["reciente"] = fuzz.trimf(meses_sin_fertilizar.universe, [0, 0, 3])
meses_sin_fertilizar["moderado"] = fuzz.trimf(meses_sin_fertilizar.universe, [2, 5, 8])
meses_sin_fertilizar["prolongado"] = fuzz.trimf(meses_sin_fertilizar.universe, [6, 12, 12])

for consecuente in [riesgo_pudricion, riesgo_falta_agua, riesgo_exceso_luz, deficiencia_nutrientes]:
    consecuente["bajo"] = fuzz.trimf(consecuente.universe, [0, 0, 40])
    consecuente["medio"] = fuzz.trimf(consecuente.universe, [20, 50, 80])
    consecuente["alto"] = fuzz.trimf(consecuente.universe, [60, 100, 100])

ENTRADAS = {
    "humedad_suelo": humedad_suelo,
    "danio_raiz": danio_raiz,
    "luz_exposicion": luz_exposicion,
    "meses_sin_fertilizar": meses_sin_fertilizar,
}

SALIDAS = {
    "riesgo_pudricion": riesgo_pudricion,
    "riesgo_falta_agua": riesgo_falta_agua,
    "riesgo_exceso_luz": riesgo_exceso_luz,
    "deficiencia_nutrientes": deficiencia_nutrientes,
}

# BASE DE REGLAS DIFUSAS

reglas = [
    ctrl.Rule(
        humedad_suelo["seco"] & luz_exposicion["intensa"] & meses_sin_fertilizar["prolongado"],
        riesgo_falta_agua["alto"],
    ),
    ctrl.Rule(
        luz_exposicion["baja"] & ~danio_raiz["grave"],
        deficiencia_nutrientes["medio"],
    ),
    ctrl.Rule(humedad_suelo["encharcado"] & danio_raiz["grave"], riesgo_pudricion["alto"]),
    ctrl.Rule(humedad_suelo["encharcado"] & danio_raiz["moderado"], riesgo_pudricion["medio"]),
    ctrl.Rule(humedad_suelo["optimo"], riesgo_pudricion["bajo"]),
    ctrl.Rule(humedad_suelo["seco"], riesgo_falta_agua["alto"]),
    ctrl.Rule(humedad_suelo["optimo"], riesgo_falta_agua["bajo"]),
    ctrl.Rule(luz_exposicion["intensa"], riesgo_exceso_luz["alto"]),
    ctrl.Rule(luz_exposicion["moderada"], riesgo_exceso_luz["medio"]),
    ctrl.Rule(luz_exposicion["baja"], riesgo_exceso_luz["bajo"]),
    ctrl.Rule(meses_sin_fertilizar["prolongado"], deficiencia_nutrientes["alto"]),
    ctrl.Rule(meses_sin_fertilizar["moderado"], deficiencia_nutrientes["medio"]),
    ctrl.Rule(meses_sin_fertilizar["reciente"], deficiencia_nutrientes["bajo"]),
]

sistema_control = ctrl.ControlSystem(reglas)

# ENDPOINT Y GENERACIÓN DE MENSAJES


class EstadoPlantaDifuso(BaseModel):
    humedad_suelo: float
    danio_raiz: float
    luz_exposicion: float
    meses_sin_fertilizar: float


def _grados_pertenencia(variable: ctrl.Antecedent, valor: float) -> dict:
    """Calcula el grado de pertenencia de un valor crisp en cada conjunto difuso."""
    return {
        nombre: round(
            float(fuzz.interp_membership(variable.universe, termino.mf, valor)), 4
        )
        for nombre, termino in variable.terms.items()
    }


@app.get("/funciones-membresia")
def funciones_membresia():
    """
    Expone universos y curvas de membresía (estáticos) para poder graficarlos
    en el frontend, al estilo de los ejemplos de scikit-fuzzy.
    """
    return {
        "entradas": {
            nombre: {
                "universo": var.universe.tolist(),
                "conjuntos": {
                    termino_nombre: termino.mf.tolist()
                    for termino_nombre, termino in var.terms.items()
                },
            }
            for nombre, var in ENTRADAS.items()
        },
        "salidas": {
            nombre: {
                "universo": var.universe.tolist(),
                "conjuntos": {
                    termino_nombre: termino.mf.tolist()
                    for termino_nombre, termino in var.terms.items()
                },
            }
            for nombre, var in SALIDAS.items()
        },
    }


@app.post("/diagnosticar")
def diagnosticar_planta(datos: EstadoPlantaDifuso):
    simulacion = ctrl.ControlSystemSimulation(sistema_control)

    simulacion.input["humedad_suelo"] = datos.humedad_suelo
    simulacion.input["danio_raiz"] = datos.danio_raiz
    simulacion.input["luz_exposicion"] = datos.luz_exposicion
    simulacion.input["meses_sin_fertilizar"] = datos.meses_sin_fertilizar

    simulacion.compute()

    r_pudricion = round(simulacion.output.get("riesgo_pudricion", 0), 2)
    r_falta_agua = round(simulacion.output.get("riesgo_falta_agua", 0), 2)
    r_exceso_luz = round(simulacion.output.get("riesgo_exceso_luz", 0), 2)
    r_deficiencia = round(simulacion.output.get("deficiencia_nutrientes", 0), 2)

    mensajes = []

    if r_pudricion > 60:
        mensajes.append("🔴 **Alerta crítica de pudrición:** El suelo está encharcado y la raíz presenta daño severo. Transplanta la planta y retira las raíces podridas.")
    elif r_pudricion > 30:
        mensajes.append("🟡 **Riesgo moderado de pudrición:** Reduce el riego y asegúrate de que la maceta tenga buen drenaje.")

    if r_falta_agua > 60:
        mensajes.append("💧 **Estrés hídrico alto:** El sustrato está muy seco. Riega inmediatamente.")
        if datos.luz_exposicion > 70:
            mensajes.append("⚠️ **Evapotranspiración acelerada:** El suelo está seco y el sol directo la está deshidratando rápidamente. Mueve la planta temporalmente a la sombra.")

    if r_exceso_luz > 60:
        mensajes.append("☀️ **Riesgo de quemadura por sol:** La exposición a la luz es demasiado intensa.")

    if r_deficiencia > 60:
        mensajes.append("🧪 **Agotamiento de nutrientes:** Han pasado muchos meses sin abonar. Aplica fertilizante suave.")
    elif r_deficiencia > 30 and datos.luz_exposicion < 30 and datos.danio_raiz < 4:
        mensajes.append("🌱 **Posible etiolación (Sombra):** La planta recibe poca luz y puede estar estirándose buscando sol. Ubícala cerca de una ventana.")

    # Grados de pertenencia de las entradas actuales en cada conjunto difuso
    # (útil para dibujar la línea/punto de "dónde caes" sobre cada curva)
    fuzzificacion = {
        "humedad_suelo": _grados_pertenencia(humedad_suelo, datos.humedad_suelo),
        "danio_raiz": _grados_pertenencia(danio_raiz, datos.danio_raiz),
        "luz_exposicion": _grados_pertenencia(luz_exposicion, datos.luz_exposicion),
        "meses_sin_fertilizar": _grados_pertenencia(meses_sin_fertilizar, datos.meses_sin_fertilizar),
    }

    return {
        "riesgo_pudricion": r_pudricion,
        "riesgo_falta_agua": r_falta_agua,
        "riesgo_exceso_luz": r_exceso_luz,
        "deficiencia_nutrientes": r_deficiencia,
        "mensajes": mensajes,
        "fuzzificacion": fuzzificacion,
        "entradas": {
            "humedad_suelo": datos.humedad_suelo,
            "danio_raiz": datos.danio_raiz,
            "luz_exposicion": datos.luz_exposicion,
            "meses_sin_fertilizar": datos.meses_sin_fertilizar,
        },
    }