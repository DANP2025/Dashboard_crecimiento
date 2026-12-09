import pandas as pd
import numpy as np
import streamlit as st
import re
import requests
from io import BytesIO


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
    import pandas as pd
    import numpy as np
    import streamlit as st
    import requests
    from io import BytesIO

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
            st.error("Error descargando Datos.")
            st.stop()
        df = pd.read_csv(BytesIO(res_datos.content))
        df.columns = df.columns.str.strip()
        df = df.dropna(subset=['Nombre y Apellido', 'Fecha de Evaluacion'], how='all')

        if 'DNI' in df.columns:
            df['DNI'] = df['DNI'].apply(normalize_dni)
            df = df[df['DNI'].notna()].copy()
        if 'Sexo' in df.columns:
            df['Sexo'] = df['Sexo'].astype(str).str.strip().str.upper()
            df['Sexo'] = df['Sexo'].replace({'MASCULINO': 'M', 'FEMENINO': 'F', 'NAN': np.nan, 'NONE': np.nan})

        # --- 2. INTERCEPTOS ---
        res_int = requests.get(url_interceptos, headers=headers, timeout=15)
        if res_int.status_code != 200:
            st.error("Error descargando Interceptos.")
            st.stop()
            
        df_int_raw = pd.read_csv(BytesIO(res_int.content), header=None)
        header_idx = 0
        for i in range(min(15, len(df_int_raw))):
            row_str = ' '.join(df_int_raw.iloc[i].astype(str)).lower()
            if 'edad' in row_str or 'age' in row_str or 'intercept' in row_str or 'b0' in row_str:
                header_idx = i
                break
                
        df_int = df_int_raw.copy()
        df_int.columns = df_int.iloc[header_idx].astype(str).str.strip()
        df_int = df_int.loc[:, ~df_int.columns.duplicated()].iloc[header_idx+1:].reset_index(drop=True)

        cols = df_int.columns.astype(str).str.lower()
        col_edad = df_int.columns[cols.str.contains('edad|age')][0] if any(cols.str.contains('edad|age')) else df_int.columns[0]
        col_b0 = df_int.columns[cols.str.contains('0|intercept')][0] if any(cols.str.contains('0|intercept')) else df_int.columns[1]
        col_b1 = df_int.columns[cols.str.contains('1|estatura|talla')][0] if any(cols.str.contains('1|estatura|talla')) else df_int.columns[2]
        col_b2 = df_int.columns[cols.str.contains('2|peso')][0] if any(cols.str.contains('2|peso')) else df_int.columns[3]
        col_b3 = df_int.columns[cols.str.contains('3|padres|media')][0] if any(cols.str.contains('3|padres|media')) else df_int.columns[4]

        df_int = df_int[[col_edad, col_b0, col_b1, col_b2, col_b3]].copy()
        df_int.columns = ['Edad_Anios', 'B0', 'B1', 'B2', 'B3']

        for c in df_int.columns:
            df_int[c] = normalize_num_series(df_int[c])

        df_int = df_int.dropna(subset=['Edad_Anios'])
        df_int['Key_Edad'] = df_int['Edad_Anios'].apply(lambda x: f"{float(x):.1f}")

    except Exception as e:
        st.error(f"Error procesando datos en la nube: {e}")
        st.stop()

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
    
    cols_estaticas = ['Altura del padre', 'Altura de la madre', 'Posicion', 'URLFOTO']
    for col in cols_estaticas:
        if col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].replace(r'^\s*$', np.nan, regex=True)
            df[col] = df.groupby('DNI')[col].ffill().bfill()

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

    df['Delta_Altura_cm'] = np.nan
    df['Delta_Edad_años'] = np.nan
    df['Gr.T'] = np.nan
    for dni, idx in df.groupby('DNI', sort=False).groups.items():
        group = df.loc[idx].sort_values('Fecha de Evaluacion')
        result = calculate_growth(group)
        df.loc[group.index, 'Gr.T'] = result.values

    df['Leg'] = df['Altura de Pie'] - df['Altura sentado']
    df['Pxt'] = np.where(df['Altura de Pie'] > 0, (df['Peso'] / df['Altura de Pie']) * 100, np.nan)
    
    mirwald = -9.236 + 0.0002708 * df['Leg'] * df['Altura sentado'] - 0.001663 * df['Edad_Decimal'] * df['Leg'] + 0.007216 * df['Edad_Decimal'] * df['Altura sentado'] + 0.02292 * df['Pxt']
    
    df['AltPadre_cm'] = np.where((df['Altura del padre'] > 0) & (df['Altura del padre'] < 3), df['Altura del padre'] * 100, df['Altura del padre'])
    df['AltMadre_cm'] = np.where((df['Altura de la madre'] > 0) & (df['Altura de la madre'] < 3), df['Altura de la madre'] * 100, df['Altura de la madre'])
    
    df['AltPadre_cm'] = np.where(df['AltPadre_cm'].isna() & df['AltMadre_cm'].notna(), df['AltMadre_cm'] + 13.0, df['AltPadre_cm'])
    df['AltMadre_cm'] = np.where(df['AltMadre_cm'].isna() & df['AltPadre_cm'].notna(), df['AltPadre_cm'] - 13.0, df['AltMadre_cm'])
    df['Predictor_Genetico'] = ((df['AltPadre_cm'] + df['AltMadre_cm']) / 2)

    moore2 = -7.999994 + 0.0036124 * (df['Edad_Decimal'] * df['Altura de Pie'])
    valid_mirwald = mirwald.between(-3.5, 2.5) & (df['Leg'] > 0) & (df['Altura sentado'] > 0)
    valid_moore2 = (df['Edad_Decimal'] > 0) & (df['Altura de Pie'] > 0)
    df['M.O'] = np.where(valid_mirwald, mirwald, np.where(valid_moore2, moore2, np.nan))
    
    df['Edad Biológica'] = df['Edad_Decimal'] + df['M.O']
    df['Edad PHV'] = df['Edad_Decimal'] - df['M.O']

    df['EdadParaTabla'] = (np.floor(df['Edad_Decimal'] * 2 + 0.5) / 2)
    df['Key_Edad'] = df['EdadParaTabla'].apply(lambda x: f"{float(x):.1f}" if pd.notna(x) else "NaN")
    
    df_int = df_int.drop_duplicates(subset=['Key_Edad'], keep='first')
    df = pd.merge(df, df_int, on='Key_Edad', how='left')

    min_edad = pd.to_numeric(df_int['Edad_Anios'], errors='coerce').min()
    max_edad = pd.to_numeric(df_int['Edad_Anios'], errors='coerce').max()
    edad_en_rango = df['Edad_Decimal'].between(min_edad - 0.5, max_edad + 1.0)
    df['EdadParaTabla'] = np.where(edad_en_rango,
                                    df['Edad_Decimal'].clip(lower=min_edad, upper=max_edad),
                                    np.nan)
    df['EdadParaTabla'] = df['EdadParaTabla'].apply(lambda x: np.floor(x * 2 + 0.5) / 2 if pd.notna(x) else np.nan)
    df['Key_Edad'] = df['EdadParaTabla'].apply(lambda x: f"{float(x):.1f}" if pd.notna(x) else np.nan)
    df = df.drop(columns=[c for c in ['Edad_Anios','B0','B1','B2','B3'] if c in df.columns], errors='ignore')
    df = pd.merge(df, df_int[['Key_Edad','B0','B1','B2','B3']], on='Key_Edad', how='left')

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

    if 'Sexo' in df.columns:
        female_mask = df['Sexo'].eq('F')
        for col in ['M.O', 'Edad Biológica', 'Edad PHV', 'Altura_Adulta_Predicha', '% PHV']:
            if col in df.columns:
                df.loc[female_mask, col] = np.nan

    def categorizar(row):
        if 'Sexo' in row and pd.notna(row['Sexo']) and str(row['Sexo']).upper() == 'F':
            return "Requiere calibración femenina"
        if pd.isna(row['M.O']) or pd.isna(row['Gr.T']): return "Sin datos"
        if row['M.O'] < 0 and row['Gr.T'] < 7.2: return "Entrenamiento normal. Enfocar en tecnica."
        if row['M.O'] < 0 and row['Gr.T'] >= 7.2: return "Reducir volumen. Evitar picos."
        if row['M.O'] >= 0 and row['Gr.T'] < 7.2: return "Progresión de fuerza."
        return "Limitar impacto."

    df['Decision_Entrenamiento'] = df.apply(categorizar, axis=1)
    df['Iniciales'] = df['Nombre y Apellido'].apply(lambda x: "".join([p[0].upper() for p in str(x).split()[:2]]) if pd.notna(x) else "")

    df_latest = df.sort_values('Fecha de Evaluacion').groupby('DNI').tail(1).reset_index(drop=True)
    return df, df_latest
