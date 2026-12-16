import pandas as pd
import numpy as np
import streamlit as st
import re
import requests
import logging
from io import BytesIO


KHAMIS_ROCHE_MASCULINO_OFICIAL = {
    8.0: (-28.1169, 1.06853, -0.26194, 0.44469),
    8.5: (-28.2499, 1.06572, -0.25905, 0.43171),
    9.0: (-28.3392, 1.05166, -0.25341, 0.42776),
    9.5: (-28.2970, 1.02174, -0.24253, 0.43593),
    10.0: (-28.0365, 0.97135, -0.22388, 0.45932),
    10.5: (-27.5047, 0.89589, -0.19495, 0.50101),
    11.0: (-26.6490, 0.81239, -0.16267, 0.54781),
    11.5: (-25.4165, 0.74134, -0.13533, 0.58409),
    12.0: (-23.7546, 0.68325, -0.11242, 0.60927),
    12.5: (-21.8580, 0.63869, -0.09341, 0.62279),
    13.0: (-19.9726, 0.60818, -0.07781, 0.62407),
    13.5: (-18.1225, 0.59228, -0.06509, 0.61253),
    14.0: (-16.3319, 0.59151, -0.05474, 0.58762),
    14.5: (-14.6249, 0.60643, -0.04626, 0.54875),
    15.0: (-13.0256, 0.63757, -0.03913, 0.49536),
    15.5: (-11.4535, 0.68548, -0.03283, 0.42687),
    16.0: (-9.9801, 0.75069, -0.02685, 0.34271),
    16.5: (-8.8577, 0.83375, -0.02069, 0.24231),
    17.0: (-8.3388, 0.93520, -0.01383, 0.12510),
    17.5: (-8.6756, 1.05558, -0.00575, -0.00950),
}

KHAMIS_ROCHE_FEMENINO_OFICIAL = {
    8.0: (-6.2372, 1.051, -0.61704, 0.315),
    8.5: (-5.6065, 1.010, -0.55992, 0.321),
    9.0: (-4.7523, 0.960, -0.50644, 0.333),
    9.5: (-2.7008, 0.900, -0.45755, 0.350),
    10.0: (0.8509, 0.828, -0.41421, 0.373),
    10.5: (5.0140, 0.742, -0.37737, 0.402),
    11.0: (8.9002, 0.672, -0.34360, 0.420),
    11.5: (11.6256, 0.642, -0.30899, 0.417),
    12.0: (12.3038, 0.645, -0.27405, 0.395),
    12.5: (10.8687, 0.674, -0.23922, 0.359),
    13.0: (8.1636, 0.723, -0.20501, 0.312),
    13.5: (4.6609, 0.784, -0.17174, 0.258),
    14.0: (0.8230, 0.851, -0.13999, 0.202),
    14.5: (-2.8759, 0.916, -0.11015, 0.148),
    15.0: (-5.9704, 0.973, -0.08271, 0.099),
    15.5: (-7.8823, 1.015, -0.05807, 0.059),
    16.0: (-8.0743, 1.035, -0.03668, 0.033),
    16.5: (-6.1381, 1.026, -0.01904, 0.024),
    17.0: (-1.6657, 0.981, -0.00560, 0.036),
    17.5: (5.7506, 0.892, 0.00000, 0.073),
}


def normalize_num_series(series):
    s = series.astype(str).str.strip().str.replace(',', '.', regex=False)
    s = s.str.replace('\u2212', '-', regex=False).str.replace('\u2013', '-', regex=False).str.replace('\u2014', '-', regex=False)
    s = s.str.replace(r'[^0-9.-]', '', regex=True)
    return pd.to_numeric(s, errors='coerce')


def normalize_dni(value):
    if pd.isna(value):
        return np.nan
    dni = str(value).strip()
    dni = re.sub(r'\.0$', '', dni, flags=re.IGNORECASE)
    dni = re.sub(r'[\.\-\s]', '', dni)
    dni = dni.strip()
    return dni if dni and dni.lower() not in ('nan', 'none') else np.nan


def clasificar_ritmo_madurativo(edad_phv, sexo_norm):
    if pd.isna(edad_phv):
        return "--"
    if str(sexo_norm).upper() == "F":
        if edad_phv < 11.5:
            return "Temprano"
        if edad_phv <= 12.5:
            return "Normal"
        return "Tardío"
    if edad_phv < 13.5:
        return "Temprano"
    if edad_phv <= 14.5:
        return "Normal"
    return "Tardío"


def official_intercepts():
    rows = [
        (age, *coefficients)
        for age, coefficients in KHAMIS_ROCHE_MASCULINO_OFICIAL.items()
    ]
    result = pd.DataFrame(rows, columns=['Edad_Anios', 'B0', 'B1', 'B2', 'B3'])
    result['Key_Edad'] = result['Edad_Anios'].map(lambda age: f"{age:.1f}")
    return result


def parse_intercepts_table(raw_table):
    header_idx = 0
    for i in range(min(15, len(raw_table))):
        row_text = ' '.join(raw_table.iloc[i].astype(str)).lower()
        if ('edad' in row_text or 'age' in row_text) and (
            'b0' in row_text or 'intercept' in row_text
        ):
            header_idx = i
            break

    table = raw_table.copy()
    table.columns = table.iloc[header_idx].astype(str).str.strip()
    table = table.loc[:, ~table.columns.duplicated()]
    table = table.iloc[header_idx + 1:].reset_index(drop=True)
    lowered = table.columns.astype(str).str.lower()

    def find_column(pattern, fallback_index):
        matching = table.columns[lowered.str.contains(pattern, regex=True)]
        return matching[0] if len(matching) else table.columns[fallback_index]

    age_col = find_column(r'edad|age', 0)
    b0_col = find_column(r'(?:^|[^a-z0-9])b\s*0(?:[^0-9]|$)|intercept', 1)
    b1_col = find_column(r'(?:^|[^a-z0-9])b\s*1(?:[^0-9]|$)|estatura|talla', 2)
    b2_col = find_column(r'(?:^|[^a-z0-9])b\s*2(?:[^0-9]|$)|peso', 3)
    b3_col = find_column(r'(?:^|[^a-z0-9])b\s*3(?:[^0-9]|$)|padres|media', 4)
    result = table[[age_col, b0_col, b1_col, b2_col, b3_col]].copy()
    result.columns = ['Edad_Anios', 'B0', 'B1', 'B2', 'B3']

    for column in result.columns:
        result[column] = normalize_num_series(result[column])
    return result.dropna(subset=['Edad_Anios'])


def validate_intercepts(intercepts):
    required_ages = np.arange(8.0, 16.0 + 0.25, 0.5)
    if not {'Edad_Anios', 'B0', 'B1', 'B2', 'B3'}.issubset(intercepts.columns):
        return False

    available = intercepts.dropna(subset=['Edad_Anios']).copy()
    available['Edad_Anios'] = pd.to_numeric(available['Edad_Anios'], errors='coerce')
    available = available.dropna(subset=['Edad_Anios']).drop_duplicates(
        subset=['Edad_Anios'], keep='first'
    ).set_index('Edad_Anios')
    if not all(age in available.index for age in required_ages):
        return False

    tolerances = {'B0': 1.0, 'B1': 0.05, 'B2': 0.05, 'B3': 0.05}
    for age in required_ages:
        values = available.loc[age, ['B0', 'B1', 'B2', 'B3']]
        reference = KHAMIS_ROCHE_MASCULINO_OFICIAL[float(age)]
        if not values.notna().all():
            return False
        if not (
            values['B0'] < 0
            and values['B1'] > 0
            and values['B2'] < 0
            and values['B3'] > 0
        ):
            return False
        if any(abs(values[column] - ref) > tolerances[column]
               for column, ref in zip(('B0', 'B1', 'B2', 'B3'), reference)):
            return False
    return True


def resolve_intercepts(sheet_intercepts):
    try:
        if sheet_intercepts is None or not validate_intercepts(sheet_intercepts):
            raise ValueError("la tabla descargada no supera la validación interna")

        result = sheet_intercepts.copy()
        result['Edad_Anios'] = pd.to_numeric(result['Edad_Anios'], errors='coerce')
        for column in ['B0', 'B1', 'B2', 'B3']:
            result[column] = pd.to_numeric(result[column], errors='coerce')
        result = result.dropna(subset=['Edad_Anios']).drop_duplicates(
            subset=['Edad_Anios'], keep='first'
        )

        official = official_intercepts()
        result = result[result['Edad_Anios'].isin(official['Edad_Anios'])]
        missing_extension = official[
            official['Edad_Anios'].isin([16.5, 17.0, 17.5])
            & ~official['Edad_Anios'].isin(result['Edad_Anios'])
        ]
        result = pd.concat([result, missing_extension], ignore_index=True)
        result['Key_Edad'] = result['Edad_Anios'].map(lambda age: f"{age:.1f}")
        return result[['Edad_Anios', 'Key_Edad', 'B0', 'B1', 'B2', 'B3']]
    except Exception as error:
        logging.warning(
            "La hoja Interceptos no está disponible o no pasó la validación; "
            "se usarán los coeficientes oficiales de respaldo: %s",
            error,
        )
        return official_intercepts()


def build_training_guidance(mo_val, grt_val, phv_pct):
    if pd.isna(mo_val):
        phase = "DATOS INSUFICIENTES"
        conditional_focus = {
            "Fuerza": "No se prescribe trabajo específico de fuerza hasta completar la evaluación antropométrica.",
            "Velocidad": "No se prescribe trabajo específico de velocidad hasta completar la evaluación antropométrica.",
            "Resistencia": "No se prescribe trabajo específico de resistencia hasta completar la evaluación antropométrica.",
        }
        technical_focus = [
            ("EVALUACIÓN PENDIENTE", "Agendar evaluación antropométrica completa para definir la etapa madurativa del jugador."),
            ("CONTINUIDAD GRUPAL", "Mantener las tareas técnico-tácticas habituales del grupo observando la tolerancia individual a las cargas."),
        ]
        risk = "No se clasifica la fase biológica ni se prescribe entrenamiento específico con datos insuficientes."
        sensitive_zones = ["La etapa no se puede determinar hasta completar la evaluación antropométrica."]
        practical_guidance = [
            "Completar la evaluación antropométrica y observar la tolerancia individual de los aductores a las cargas.",
        ]
        phase_color = "#64748B"
    elif mo_val < -1:
        phase = "PRE-PHV"
        conditional_focus = {
            "Fuerza": "Desarrollar fuerza con sentadillas, bisagras, empujes y tracciones usando el peso corporal o cargas bajas supervisadas. Practicar saltos de bajo impacto y aterrizajes alineados. Fortalecer de forma progresiva la cadera, los aductores y la zona media, cuidando las placas de crecimiento abiertas.",
            "Velocidad": "Priorizar frecuencia de paso, aceleración corta, agilidad multidireccional y reacción.",
            "Resistencia": "Integrar el trabajo aeróbico en juegos reducidos con pelota.",
        }
        technical_focus = [
            ("APRENDIZAJE MOTOR", "Aprovechar la alta plasticidad del sistema nervioso para incorporar movimientos nuevos y afianzar habilidades técnicas variadas."),
            ("VERSATILIDAD POSICIONAL", "Fomentar la rotación por distintos puestos en cancha para evitar la especialización prematura y enriquecer la lectura del juego."),
            ("TOMA DE DECISIÓN", "Practicar controles orientados, pases y remates en juegos reducidos y situaciones cambiantes sin depender de la ventaja física."),
        ]
        risk = "Etapa de preparación: conviene consolidar coordinación, aterrizajes y hábitos de movimiento adecuados para el crecimiento actual."
        sensitive_zones = [
            "Talón: zona de inserción del tendón de Aquiles.",
            "Cara anterior de la rodilla: debajo de la rótula.",
            "Espina Ilíaca Anteroinferior (EIAI): zona delantera de la cadera donde inserta el cuádriceps.",
        ]
        practical_guidance = [
            "Reevaluar cada 3 a 6 meses, o antes si aparece dolor persistente o cambia la mecánica de carrera o salto.",
            "El entrenamiento de fuerza bien supervisado y progresivo fortalece el tejido óseo sin afectar el crecimiento normal.",
            "Priorizar ejercicios progresivos y de baja carga para cadera, aductores y zona media, cuidando las placas de crecimiento abiertas.",
            "No minimizar molestias ni atribuirlas a un dolor normal de crecimiento.",
        ]
        phase_color = "#10B981"
    elif mo_val <= 1:
        phase = "CIRCA-PHV"
        conditional_focus = {
            "Fuerza": "Ajustar el trabajo al crecimiento con pesos libres moderados y buen control de la pelvis y la zona media. Evitar cargas máximas y sobrecargas excéntricas agresivas. Progresar a saltos mixtos con apoyos de calidad y fortalecer de forma controlada la cadera, los aductores y la zona media.",
            "Velocidad": "Trabajar mecánica de carrera, aceleración/desaceleración y cambios de dirección (COD) técnicos. Si el crecimiento se acelera, reducir entre 20 y 40% las cargas de tracción explosiva máxima.",
            "Resistencia": "Usar trabajo aeróbico e intermitente controlado en juegos reducidos, evitando la fatiga que degrade la mecánica.",
        }
        technical_focus = [
            ("READAPTACIÓN COORDINATIVA", "Acompañar con paciencia desajustes transitorios de coordinación durante el estirón, reforzando la calidad técnica del gesto."),
            ("SIMPLICIDAD TÁCTICA", "Priorizar la orientación corporal previa al control y resoluciones simples mientras la coordinación se estabiliza."),
            ("DESAFÍO EQUILIBRADO", "Alternar tareas por madurez biológica para resolver desde lo técnico y táctico, evitando apoyarse solo en la diferencia física."),
        ]
        risk = "Durante el estirón pueden cambiar la coordinación y la tolerancia de los tejidos; ajustar la carga según el crecimiento y las molestias."
        sensitive_zones = [
            "Espina Ilíaca Anteroinferior (EIAI): zona delantera de la cadera.",
            "Tuberosidad isquiática: zona baja del glúteo donde insertan los isquiotibiales, exigida en sprints y frenados.",
            "Zona lumbar baja, rodilla y talón.",
        ]
        practical_guidance = [
            "Reevaluar cada 3 a 6 meses (idealmente cada 3 meses mientras dure el estirón rápido).",
            "El entrenamiento de fuerza bien supervisado y dosificado acompaña el desarrollo óseo sin frenar el crecimiento.",
            "Priorizar el fortalecimiento controlado de cadera, aductores y zona media con cargas moderadas para proteger la pelvis.",
            "Si la velocidad de crecimiento es acelerada, reducir entre un 20% y un 40% las cargas de tracción explosiva máxima.",
            "No minimizar molestias en aductores, cadera, rodilla o talón como dolor normal de crecimiento.",
        ]
        phase_color = "#F59E0B"
    else:
        phase = "POST-PHV"
        conditional_focus = {
            "Fuerza": "Desarrollar fuerza, masa muscular y potencia con pesos libres en distintas direcciones y saltos rápidos para mejorar la reactividad. Fortalecer también los aductores, los flexores de cadera, los isquiotibiales y la zona media.",
            "Velocidad": "Combinar fuerza con sprint y pliometría; incluir sprint máximo, aceleración/desaceleración y cambios de dirección (COD) reactivos.",
            "Resistencia": "Desarrollar resistencia específica con intervalos de alta intensidad (HIIT) y esfuerzos repetidos similares a los del partido.",
        }
        technical_focus = [
            ("PRECISIÓN A ALTA VELOCIDAD", "Consolidar controles bajo presión, pases tensos, remates y cambios de dirección integrados al ritmo real de juego."),
            ("ESPECIALIZACIÓN TÁCTICA", "Profundizar conceptos colectivos, duelos y toma de decisiones exigentes según las demandas propias del puesto."),
            ("EFICACIA BAJO FATIGA", "Sostener la calidad técnica y la lectura táctica en escenarios competitivos intensos con menor margen de tiempo y espacio."),
        ]
        risk = "Con el crecimiento más avanzado, prestar atención a las diferencias de fuerza entre grupos musculares y a la progresión de las cargas tendinosas."
        sensitive_zones = [
            "Sínfisis del pubis: unión delantera de la pelvis entre aductores y abdominales; termina de cerrarse hacia la adultez temprana.",
            "Espina Ilíaca Anterosuperior (EIAS): saliente lateral delantera de la cadera.",
            "Cresta Ilíaca: borde superior del hueso de la cadera.",
            "Musculatura y tendones: isquiotibiales y aductores si hay diferencias de fuerza o molestias.",
        ]
        practical_guidance = [
            "Reevaluar cada 3 a 6 meses, o antes si aparece dolor persistente o cambia la mecánica.",
            "Dosificar de forma gradual los aumentos de carga semanal en los entrenamientos, cuidando la tolerancia de la zona del pubis y la cadera.",
            "Consolidar el fortalecimiento específico de cadera, aductores, isquiotibiales y zona media para sostener exigencias competitivas altas.",
            "No subestimar dolores púbicos persistentes: aunque casi terminó el crecimiento en altura, la pelvis completa su maduración hacia la adultez temprana.",
        ]
        phase_color = "#3B82F6"

    if pd.isna(grt_val):
        alert_title = "TASA DE CRECIMIENTO: FALTAN DATOS"
        alert_text = "No asumir estabilidad. Faltan datos previos: completar mediciones y reevaluar en 3 a 6 meses."
        alert_hex = "#64748B"
        alert_fill = (241, 245, 249)
        alert_text_rgb = (71, 85, 105)
    elif grt_val >= 7.2:
        alert_title = f"CRECIMIENTO ACELERADO ({grt_val:.1f} cm/año)"
        alert_text = "Mayor sensibilidad de las placas de crecimiento. Reducir entre 20 y 40% las cargas de tracción explosiva máxima y ajustar según molestias."
        alert_hex = "#EF4444"
        alert_fill = (254, 226, 226)
        alert_text_rgb = (220, 38, 38)
    elif grt_val >= 5:
        alert_title = f"CRECIMIENTO MODERADO ({grt_val:.1f} cm/año)"
        alert_text = "Acompañar el estirón y monitorear la fatiga articular y muscular."
        alert_hex = "#F59E0B"
        alert_fill = (254, 243, 199)
        alert_text_rgb = (146, 64, 14)
    else:
        alert_title = f"CRECIMIENTO ESTABLE ({grt_val:.1f} cm/año)"
        alert_text = "Progresar las cargas de manera gradual y sostener el seguimiento."
        alert_hex = "#10B981"
        alert_fill = (209, 250, 229)
        alert_text_rgb = (16, 185, 129)

    phv_text = f" Estatura adulta estimada: {phv_pct:.1f}%." if pd.notna(phv_pct) else ""
    semaforo = [
        {
            "nombre": "VERDE",
            "rgb_fill": (209, 250, 229),
            "rgb_txt": (22, 101, 52),
            "accent_rgb": (16, 185, 129),
            "texto": "Molestia leve después de la sesión, sin alteración de la marcha: reducir entre 30 y 50% el volumen de saltos, sprints y remates durante dos semanas, con seguimiento cercano.",
        },
        {
            "nombre": "AMARILLO",
            "rgb_fill": (254, 243, 199),
            "rgb_txt": (146, 64, 14),
            "accent_rgb": (245, 158, 11),
            "texto": "Dolor moderado o persistente al trotar, realizar cambios de dirección o rematar: suspender temporalmente las acciones de impacto y realizar evaluación médica o kinesiológica para definir el manejo de cargas.",
        },
        {
            "nombre": "ROJO",
            "rgb_fill": (254, 226, 226),
            "rgb_txt": (153, 27, 27),
            "accent_rgb": (239, 68, 68),
            "texto": "Dolor agudo y súbito con dificultad para apoyar o caminar: detener la actividad deportiva y asistir obligatoriamente a consulta con médico o kinesiólogo.",
        },
    ]
    if not pd.isna(mo_val) and -1 <= mo_val <= 1 and not pd.isna(grt_val) and grt_val >= 7.2:
        risk += " El crecimiento acelerado requiere especial cuidado con las tracciones explosivas máximas."

    return {
        "fase": phase,
        "fase_hex": phase_color,
        "alerta_titulo": alert_title,
        "alerta_texto": alert_text,
        "alerta_hex": alert_hex,
        "alerta_rgb_fill": alert_fill,
        "alerta_rgb_txt": alert_text_rgb,
        "riesgo_resumen": risk + phv_text,
        "foco_condicional": conditional_focus,
        "foco_tecnico": technical_focus,
        "prevencion_zonas": sensitive_zones,
        "prevencion_pautas": practical_guidance,
        "semaforo": semaforo,
    }


def calculate_growth(group):
    result = pd.Series(np.nan, index=group.index, dtype='float64')
    ages = group['Edad_Decimal']
    heights = group['Altura de Pie']
    for i in range(len(group)):
        if pd.isna(ages.iloc[i]) or pd.isna(heights.iloc[i]):
            continue
        candidates = [j for j in range(i) if pd.notna(ages.iloc[j]) and pd.notna(heights.iloc[j]) and (ages.iloc[i] - ages.iloc[j]) >= 0.25]
        if not candidates:
            continue
        j = candidates[-1]
        delta_height = heights.iloc[i] - heights.iloc[j]
        delta_age = ages.iloc[i] - ages.iloc[j]
        if -0.5 <= delta_height <= 0:
            delta_height = 0.0
        if delta_height < -0.5:
            continue
        result.iloc[i] = delta_height / delta_age
    return result

@st.cache_data(ttl=3600)
def get_image_bytes(url):
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            return BytesIO(response.content)
        return None
    except:
        return None

@st.cache_data(ttl=60)
def load_data_v26():
    SHEET_ID = "1i21vHAG2ACXKz8M7_eHU9exMz6sGZ_vOBa4QXB1gjvE"
    GID_DATOS = "1766718688"
    GID_INTERCEPTOS = "1255743917"

    url_datos = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID_DATOS}"
    url_interceptos = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID_INTERCEPTOS}"

    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        # --- 1. DATOS PRINCIPALES ---
        res_datos = requests.get(url_datos, headers=headers, timeout=15)
        if res_datos.status_code != 200:
            raise requests.HTTPError(
                f"descarga de Datos respondió HTTP {res_datos.status_code}"
            )
        df = pd.read_csv(BytesIO(res_datos.content))
        df.columns = df.columns.str.strip()
        df = df.dropna(subset=['Nombre y Apellido', 'Fecha de Evaluacion'], how='all')

        if 'DNI' in df.columns:
            df['DNI'] = df['DNI'].apply(normalize_dni)
            df = df[df['DNI'].notna()].copy()
        if 'Sexo' not in df.columns:
            df['Sexo'] = 'M'

    except Exception as error:
        raise RuntimeError(f"Error procesando datos en la nube: {error}") from error

    try:
        res_int = requests.get(url_interceptos, headers=headers, timeout=15)
        if res_int.status_code != 200:
            raise requests.HTTPError(
                f"descarga de Interceptos respondió HTTP {res_int.status_code}"
            )
        df_int_raw = pd.read_csv(BytesIO(res_int.content), header=None)
        df_int = resolve_intercepts(parse_intercepts_table(df_int_raw))
    except Exception as error:
        logging.warning(
            "No se pudo descargar o procesar la hoja Interceptos; "
            "se usarán los coeficientes oficiales de respaldo: %s",
            error,
        )
        df_int = official_intercepts()

    cols_limpiar = ['Altura de Pie', 'Altura sentado', 'Peso', 'Altura del padre', 'Altura de la madre']
    for col in cols_limpiar:
        if col in df.columns:
            df[col] = normalize_num_series(df[col])

    for col in ['Altura de Pie', 'Altura sentado', 'Altura del padre', 'Altura de la madre']:
        if col in df.columns:
            df[col] = np.where((df[col] > 0) & (df[col] < 3), df[col] * 100, df[col])

    if 'Categoria' in df.columns:
        df['Categoria'] = df['Categoria'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
        df['Categoria'] = df['Categoria'].replace(['nan', 'None', ''], np.nan)

    df['Fecha de Nacimiento'] = pd.to_datetime(df['Fecha de Nacimiento'], format='mixed', dayfirst=True, errors='coerce')
    df['Fecha de Evaluacion'] = pd.to_datetime(df['Fecha de Evaluacion'], format='mixed', dayfirst=True, errors='coerce')
    
    meses_es = {1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril', 5: 'Mayo', 6: 'Junio', 
                7: 'Julio', 8: 'Agosto', 9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'}
    
    df['Mes_Año_Eval'] = df['Fecha de Evaluacion'].apply(lambda x: f"{meses_es[x.month]} {x.year}" if pd.notna(x) else np.nan)
    df['Edad_Decimal'] = (df['Fecha de Evaluacion'] - df['Fecha de Nacimiento']).dt.days / 365.25
    df = df.sort_values(by=['DNI', 'Fecha de Evaluacion'])

    sexo_limpio = df['Sexo'].astype(str).str.strip().str.upper()
    sexo_limpio = sexo_limpio.replace({
        'F': 'F', 'FEMENINO': 'F', 'FEMENINA': 'F', 'MUJER': 'F',
        'M': 'M', 'MASCULINO': 'M', 'MASCULINA': 'M', 'HOMBRE': 'M',
        'VARON': 'M', 'VARÓN': 'M',
    })
    sexo_limpio = sexo_limpio.replace(['', 'NAN', 'NONE'], np.nan)
    df['Sexo_Norm'] = sexo_limpio
    female_dnis = df.loc[df['Sexo_Norm'].eq('F'), 'DNI'].dropna().unique()

    cols_estaticas = ['Sexo_Norm', 'Altura del padre', 'Altura de la madre', 'Posicion', 'URLFOTO']
    for col in cols_estaticas:
        if col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].replace(r'^\s*$', np.nan, regex=True)
            df[col] = df.groupby('DNI')[col].ffill().bfill()
    df['Sexo_Norm'] = np.where(df['DNI'].isin(female_dnis), 'F', 'M')

    # FIX CRÍTICO PARA FOTOS: Usar el endpoint thumbnail en lugar de uc?export=download
    def normalize_photo_url(url):
        if pd.isna(url) or str(url).strip() == "": return np.nan
        url_str = str(url).strip()
        import re
        match1 = re.search(r'/d/([a-zA-Z0-9_-]+)', url_str)
        match3 = re.search(r'id=([a-zA-Z0-9_-]+)', url_str)
        if match1: return f"https://drive.google.com/thumbnail?id={match1.group(1)}&sz=w800"
        elif match3: return f"https://drive.google.com/thumbnail?id={match3.group(1)}&sz=w800"
        return url_str

    if 'URLFOTO' in df.columns:
        df['URLFOTO'] = df['URLFOTO'].apply(normalize_photo_url)

    df['Gr.T'] = np.nan
    for dni, idx in df.groupby('DNI', sort=False).groups.items():
        group = df.loc[idx].sort_values('Fecha de Evaluacion')
        result = calculate_growth(group)
        df.loc[group.index, 'Gr.T'] = result.values

    df['Leg'] = df['Altura de Pie'] - df['Altura sentado']
    df['Pxt'] = np.where(df['Altura de Pie'] > 0, (df['Peso'] / df['Altura de Pie']) * 100, np.nan)

    is_female = df['Sexo_Norm'].eq('F')
    mirwald_m = -9.236 + 0.0002708 * (df['Leg'] * df['Altura sentado']) - 0.001663 * (df['Edad_Decimal'] * df['Leg']) + 0.007216 * (df['Edad_Decimal'] * df['Altura sentado']) + 0.02292 * df['Pxt']
    mirwald_f = -9.376 + 0.0001882 * (df['Leg'] * df['Altura sentado']) + 0.0022 * (df['Edad_Decimal'] * df['Leg']) + 0.005841 * (df['Edad_Decimal'] * df['Altura sentado']) - 0.002658 * (df['Edad_Decimal'] * df['Peso']) + 0.07693 * df['Pxt']
    mirwald = np.where(is_female, mirwald_f, mirwald_m)

    df['AltPadre_cm'] = np.where((df['Altura del padre'] > 0) & (df['Altura del padre'] < 3), df['Altura del padre'] * 100, df['Altura del padre'])
    df['AltMadre_cm'] = np.where((df['Altura de la madre'] > 0) & (df['Altura de la madre'] < 3), df['Altura de la madre'] * 100, df['Altura de la madre'])
    df['AltPadre_cm'] = np.where(df['AltPadre_cm'].isna() & df['AltMadre_cm'].notna(), df['AltMadre_cm'] + 13.0, df['AltPadre_cm'])
    df['AltMadre_cm'] = np.where(df['AltMadre_cm'].isna() & df['AltPadre_cm'].notna(), df['AltPadre_cm'] - 13.0, df['AltMadre_cm'])
    df['Predictor_Genetico'] = (df['AltPadre_cm'] + df['AltMadre_cm']) / 2

    moore2_m = -7.999994 + 0.0036124 * (df['Edad_Decimal'] * df['Altura de Pie'])
    moore2_f = -7.709133 + 0.0042232 * (df['Edad_Decimal'] * df['Altura de Pie'])
    moore2 = np.where(is_female, moore2_f, moore2_m)
    valid_mirwald = pd.Series(mirwald, index=df.index).between(-3.5, 2.5) & (df['Leg'] > 0) & (df['Altura sentado'] > 0) & (df['Peso'] > 0)
    valid_moore2 = (df['Edad_Decimal'] > 0) & (df['Altura de Pie'] > 0)
    df['M.O'] = np.where(valid_mirwald, mirwald, np.where(valid_moore2, moore2, np.nan))
    df['Edad PHV'] = df['Edad_Decimal'] - df['M.O']

    min_edad = pd.to_numeric(df_int['Edad_Anios'], errors='coerce').min()
    max_edad = pd.to_numeric(df_int['Edad_Anios'], errors='coerce').max()
    edad_en_rango = df['Edad_Decimal'].between(7.5, 18.5)
    df['EdadParaTabla'] = np.where(
        edad_en_rango,
        df['Edad_Decimal'].clip(lower=8.0, upper=17.5),
        np.nan,
    )
    df['EdadParaTabla'] = df['EdadParaTabla'].apply(
        lambda x: np.floor(x * 2 + 0.5) / 2 if pd.notna(x) else np.nan
    )
    df['Key_Edad'] = df['EdadParaTabla'].apply(
        lambda x: f"{float(x):.1f}" if pd.notna(x) else np.nan
    )

    df_int = df_int.drop_duplicates(subset=['Key_Edad'], keep='first').copy()
    df_int['Sexo_Norm'] = 'M'
    df_int_f = pd.DataFrame([
        {'Edad_Anios': age, 'Sexo_Norm': 'F', 'Key_Edad': f"{age:.1f}",
         'B0': coeff[0], 'B1': coeff[1], 'B2': coeff[2], 'B3': coeff[3]}
        for age, coeff in KHAMIS_ROCHE_FEMENINO_OFICIAL.items()
    ])
    df_int_all = pd.concat([
        df_int[['Sexo_Norm', 'Key_Edad', 'B0', 'B1', 'B2', 'B3']],
        df_int_f,
    ], ignore_index=True).drop_duplicates(subset=['Sexo_Norm', 'Key_Edad'], keep='first')
    df = pd.merge(
        df,
        df_int_all[['Sexo_Norm', 'Key_Edad', 'B0', 'B1', 'B2', 'B3']],
        on=['Sexo_Norm', 'Key_Edad'],
        how='left',
    )

    kr_valid = (df['Altura de Pie'] > 0) & (df['Peso'] > 0) & df[['B0','B1','B2','B3']].notna().all(axis=1) & df['Predictor_Genetico'].notna()
    df['Altura_Adulta_Predicha'] = np.where(
        kr_valid,
        df['B0'] + df['B1'] * df['Altura de Pie'] + df['B2'] * df['Peso'] + df['B3'] * df['Predictor_Genetico'],
        np.nan
    )
    df['Altura_Adulta_Predicha'] = df['Altura_Adulta_Predicha'].where(df['Altura_Adulta_Predicha'] > 0)
    df['% PHV'] = np.where(df['Altura_Adulta_Predicha'] > 0,
                           (df['Altura de Pie'] / df['Altura_Adulta_Predicha']) * 100,
                           np.nan)
    df['Error_KR_50'] = np.where(is_female, 1.7, 2.2)
    df['Error_KR_90'] = np.where(is_female, 4.3, 5.3)

    df['Fecha_Eval_Prev'] = df.groupby('DNI')['Fecha de Evaluacion'].shift(1)
    df['Meses_Desde_Prev'] = (df['Fecha de Evaluacion'] - df['Fecha_Eval_Prev']).dt.days / 30.4375
    df['Delta_Talla_Prev_cm'] = df.groupby('DNI')['Altura de Pie'].diff()
    df['Delta_Peso_Prev_kg'] = df.groupby('DNI')['Peso'].diff()
    df['Fecha_Eval_Str'] = df['Fecha de Evaluacion'].apply(
        lambda x: x.strftime('%d/%m/%Y') if pd.notna(x) else ""
    )

    def categorizar(row):
        if pd.isna(row['M.O']) or pd.isna(row['Gr.T']): return "Sin datos"
        if row['M.O'] < 0 and row['Gr.T'] < 7.2: return "Entrenamiento normal. Enfocar en tecnica."
        if row['M.O'] < 0 and row['Gr.T'] >= 7.2: return "Reducir volumen. Evitar picos."
        if row['M.O'] >= 0 and row['Gr.T'] < 7.2: return "Progresión de fuerza."
        return "Limitar impacto."

    df['Decision_Entrenamiento'] = df.apply(categorizar, axis=1)
    df['Iniciales'] = df['Nombre y Apellido'].apply(lambda x: "".join([p[0].upper() for p in str(x).split()[:2]]) if pd.notna(x) else "")

    df_latest = df.sort_values('Fecha de Evaluacion').groupby('DNI').tail(1).reset_index(drop=True)
    return df, df_latest
