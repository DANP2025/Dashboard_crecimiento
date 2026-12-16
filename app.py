import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
import base64
import html
import data_processor
from pdf_generator import create_pdf

# Configuración inicial
st.set_page_config(page_title="Bio-Banding Institucional", page_icon="⚽", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
    <style>
    [data-testid="collapsedControl"] { display: none; }
    section[data-testid="stSidebar"] { display: none; }
    
    @import url('https://fonts.cdnfonts.com/css/agency-fb');
    html, body, [class*="css"], p, span, div, label, h1, h2, h3, h4, h5, h6, button, th, td { 
        font-family: 'Agency FB', 'Segoe UI', Roboto, Helvetica, sans-serif !important; 
    }
    
    html, body, [class*="css"] { font-size: 20px !important; }
    
    .stSelectbox label { font-size: 1.5rem !important; font-weight: 800 !important; color: #0F172A !important; letter-spacing: 1px; }
    
    .stTabs [data-baseweb="tab-list"] { gap: 10px; border-bottom: 3px solid #3B82F6; padding-top: 15px; }
    .stTabs [data-baseweb="tab"] {
        height: 60px; background-color: #f8f9fa; border-radius: 12px 12px 0px 0px;
        padding: 10px 35px; color: #555; font-size: 26px !important; font-weight: 700;
        border: 2px solid #e0e0e0; border-bottom: none; transition: all 0.3s ease; letter-spacing: 1px;
    }
    .stTabs [data-baseweb="tab"]:hover { background-color: #E2E8F0; color: #0F172A; }
    .stTabs [aria-selected="true"] { background-color: #3B82F6 !important; color: white !important; border-color: #3B82F6 !important; }
    
    .kpi-card {
        background-color: #ffffff; border-radius: 15px; padding: 15px 15px;
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.08); border-left: 8px solid #3B82F6;
        transition: transform 0.3s ease, box-shadow 0.3s ease; margin-bottom: 20px; 
        border-right: 1px solid #f0f0f0; border-top: 1px solid #f0f0f0; border-bottom: 1px solid #f0f0f0;
    }
    .kpi-card:hover { transform: translateY(-8px); box-shadow: 0 12px 30px rgba(59, 130, 246, 0.2); }
    .kpi-val { font-size: 3.2rem !important; font-weight: 900; color: #0F172A; margin: 0; line-height: 1; }
    .kpi-label { font-size: 1.1rem !important; color: #7f8c8d; margin: 0; text-transform: uppercase; letter-spacing: 1px; font-weight: 700; margin-top: 5px; white-space: normal; line-height: 1.1; }
    
    .sticky-player {
        position: fixed; top: 15px; right: 25px; background-color: rgba(255, 255, 255, 0.95);
        padding: 6px 20px 6px 6px; border-radius: 60px; box-shadow: 0 6px 20px rgba(0,0,0,0.15);
        z-index: 999999; display: flex; align-items: center; gap: 12px;
        border: 3px solid #3B82F6; backdrop-filter: blur(8px);
    }
    .sticky-player img { border-radius: 50%; width: 45px; height: 45px; object-fit: cover; border: 2px solid #E2E8F0; }
    .sticky-player-name { font-size: 22px; font-weight: 900; color: #0F172A; text-transform: uppercase; white-space: nowrap; letter-spacing: 1px;}
    
    .custom-container { width: 100%; overflow-x: hidden !important; overflow-y: auto; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); margin-bottom: 20px; border: 1px solid #e0e0e0; }
    .custom-table { width: 100%; border-collapse: collapse; font-family: 'Agency FB', sans-serif; background-color: white; table-layout: fixed; }
    .custom-table thead th {
        background-color: #3B82F6 !important; color: white !important; padding: 10px 5px !important;
        text-align: center !important; white-space: pre-wrap !important; word-wrap: break-word !important;
        font-size: 16px !important; border: 1px solid #2563EB !important; line-height: 1.1 !important;
        vertical-align: middle !important; position: sticky; top: 0; z-index: 2;
    }
    .custom-table tbody td { padding: 8px 5px !important; border: 1px solid #eee !important; text-align: center !important; vertical-align: middle !important; font-size: 16px !important; color: #333; word-wrap: break-word !important; }
    .custom-table tbody tr:nth-child(even) { background-color: #f8f9fa; }
    .custom-table tbody tr:hover { background-color: #e8f8f5; }
    </style>
""", unsafe_allow_html=True)

def render_html_table(styled_df, height="500px"):
    try: styled_df = styled_df.hide(axis="index")
    except: 
        try: styled_df = styled_df.hide_index()
        except: pass
    styled_df = styled_df.set_table_attributes('class="custom-table"')
    html = styled_df.to_html()
    st.markdown(f'<div class="custom-container" style="max-height: {height};">{html}</div>', unsafe_allow_html=True)

def get_base64_image(img_bytes):
    if img_bytes: return base64.b64encode(img_bytes.getvalue()).decode()
    return ""

logo_html = ""
try:
    with open("LogoDaniel Peso.png", "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode()
    logo_html = f"<img src='data:image/png;base64,{encoded_string}' style='width: 280px; margin-bottom: 15px;'>"
except: pass



col_empty, col_title, col_empty2 = st.columns([1, 8, 1])
with col_title:
    st.markdown(f"""
        <div style='margin-bottom: 15px; text-align: center;'>{logo_html}<h1 style='color: #0F172A; font-weight: 900; margin: 0; font-size: 3.5rem; line-height: 1.2; letter-spacing: 1px;'>DASHBOARD MADURACIÓN BIOLÓGICA</h1></div>
    """, unsafe_allow_html=True)

# =========================================================
# FIX CRÍTICO: IMPORTADOR DINÁMICO (A PRUEBA DE VERSIONES)
# =========================================================
try:
    load_funcs = [f for f in dir(data_processor) if f.startswith('load_data')]
    def get_version_number(func_name):
        try: return int(func_name.split('_v')[-1])
        except: return 0
    latest_load_func = sorted(load_funcs, key=get_version_number)[-1] if load_funcs else None
    
    if latest_load_func:
        load_data_func = getattr(data_processor, latest_load_func)
        df_historico, df_latest = load_data_func()
    else:
        st.error("Error crítico: Función de carga de datos no encontrada en data_processor.py")
        st.stop()
except Exception as e:
    st.error(f"Error cargando datos: {e}")
    st.stop()

if not df_latest.empty:
    st.markdown("<br>", unsafe_allow_html=True)
    
    col_f1, col_f2, col_f3, col_f4 = st.columns([1, 1, 1, 1])
    fechas_ordenadas = df_historico.sort_values('Fecha de Evaluacion')
    fechas_cronologicas = fechas_ordenadas['Mes_Año_Eval'].dropna().unique()
    
    with col_f1: fecha_sel = st.selectbox("FECHA DE EVALUACIÓN", ["Todos"] + list(fechas_cronologicas))
    if fecha_sel != "Todos":
        df_base = df_historico[df_historico['Mes_Año_Eval'] == fecha_sel].copy()
        df_base = df_base.sort_values('Fecha de Evaluacion').groupby('DNI').tail(1).reset_index(drop=True)
    else:
        df_base = df_latest.copy()

    with col_f2: pos_sel = st.selectbox("POSICIÓN", ["Todos"] + sorted(df_base['Posicion'].dropna().unique()))
    if pos_sel != "Todos": df_base = df_base[df_base['Posicion'] == pos_sel]

    with col_f3: cat_sel = st.selectbox("CATEGORÍA", ["Todos"] + sorted(df_base['Categoria'].dropna().unique()))
    if cat_sel != "Todos": df_base = df_base[df_base['Categoria'] == cat_sel]

    jug_rows = df_base[['Nombre y Apellido', 'DNI']].dropna(subset=['Nombre y Apellido']).drop_duplicates()
    jug_labels = []
    jug_to_dni = {}
    for _, row in jug_rows.sort_values(['Nombre y Apellido', 'DNI']).iterrows():
        name = str(row['Nombre y Apellido'])
        dni = str(row['DNI'])
        label = f"{name} — DNI {dni}" if jug_rows['Nombre y Apellido'].eq(name).sum() > 1 else name
        jug_labels.append(label)
        jug_to_dni[label] = dni

    with col_f4: jug_sel = st.selectbox("JUGADOR", ["Todos"] + jug_labels)

    df_filtrado = df_base.copy()
    selected_dni = None
    if jug_sel != "Todos":
        selected_dni = jug_to_dni[jug_sel]
        df_filtrado = df_filtrado[df_filtrado['DNI'].astype(str) == str(selected_dni)]

    # =========================================================
    # FIX: REDONDEO GLOBAL PARA EVITAR DECIMALES INFINITOS EN TOOLTIPS
    # =========================================================
    for col in ['M.O', 'Gr.T', '% PHV', 'Edad_Decimal', 'Edad PHV']:
        if col in df_filtrado.columns:
            df_filtrado[col] = df_filtrado[col].round(2)

    data_jug = pd.DataFrame()
    if jug_sel != "Todos":
        data_jug = df_filtrado[df_filtrado['DNI'].astype(str) == str(selected_dni)]
        if not data_jug.empty:
            img_bytes = None
            if 'URLFOTO' in data_jug.columns and pd.notna(data_jug['URLFOTO'].values[0]):
                get_image_func = getattr(data_processor, 'get_image_bytes', None)
                if get_image_func:
                    img_bytes = get_image_func(data_jug['URLFOTO'].values[0])
            
            if img_bytes:
                b64_img = get_base64_image(img_bytes)
                st.markdown(f"""
                <div class="sticky-player">
                    <img src="data:image/jpeg;base64,{b64_img}">
                    <span class="sticky-player-name">{html.escape(jug_sel)}</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="sticky-player" style="padding-left: 20px;">
                    <span class="sticky-player-name">👤 {html.escape(jug_sel)}</span>
                </div>
                """, unsafe_allow_html=True)

            if 'current_jug' not in st.session_state or st.session_state['current_jug'] != jug_sel:
                st.session_state['current_jug'] = jug_sel
                st.session_state['pdf_ready'] = False
                st.session_state['pdf_bytes'] = None

            c1, c2, c3 = st.columns([1.5, 2, 1.5])
            with c2:
                if img_bytes:
                    b64_img_main = get_base64_image(img_bytes)
                    st.markdown(f"""
                    <div style="display: flex; justify-content: center; margin-bottom: 20px;">
                        <img src="data:image/jpeg;base64,{b64_img_main}" style="width: 170px; height: 170px; object-fit: cover; border-radius: 15px; border: 3px solid #3B82F6; box-shadow: 0 6px 15px rgba(0,0,0,0.15);">
                    </div>
                    """, unsafe_allow_html=True)
                
                if not st.session_state['pdf_ready']:
                    if st.button("⚙️ Generar reporte", use_container_width=True):
                        with st.spinner("Generando reporte..."):
                            try:
                                pdf_bytes = create_pdf(jug_sel, data_jug, df_filtrado, df_historico)
                                if isinstance(pdf_bytes, (bytes, bytearray)) and len(pdf_bytes) > 4:
                                    st.session_state['pdf_bytes'] = bytes(pdf_bytes)
                                    st.session_state['pdf_ready'] = True
                                    st.rerun()
                                else:
                                    st.session_state['pdf_ready'] = False
                                    st.error("No se pudo generar un PDF válido. Revise los datos y vuelva a intentarlo.")
                            except Exception as exc:
                                st.session_state['pdf_ready'] = False
                                st.error(f"Error renderizando el PDF: {exc}")
                else:
                    st.download_button("📥 Descargar reporte", data=st.session_state['pdf_bytes'], file_name=f"Reporte_{jug_sel}.pdf", mime='application/pdf', use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    tab_dep, tab_perf, tab_con, tab_est = st.tabs(["👥 Matriz Plantel", "👤 Perfil Individual", "🌍 Monitor de Maduración", "🏋️‍♂️ Estrategia de Entrenamiento"])

    plotly_font_config = dict(size=20, color="#333", family="Agency FB, Segoe UI, Arial")
    plotly_hover_config = dict(font_size=22, font_family="Agency FB, Segoe UI, Arial")

    def style_dataframe(df_styled, font_size="16px"):
        df_styled = df_styled.set_properties(**{'font-size': font_size, 'padding': '6px 8px', 'font-family': 'Agency FB', 'text-align': 'center'})
        df_styled = df_styled.set_table_styles([
            {'selector': 'th', 'props': [('font-size', font_size), ('font-family', 'Agency FB'), ('white-space', 'pre-wrap'), ('text-align', 'center'), ('vertical-align', 'middle')]}
        ])
        return df_styled

    def generar_formato(df):
        fmt = {}
        for c in df.columns:
            if c in ['Edad', 'Edad\nPHV', 'Gr.T', 'M.O', '%\nMadurez', '%\nPAH', '% PHV', 'Maturity Offset\n(Años al PHV)', 'Velocidad de\nCrecimiento\n(Δ cm/año)']:
                fmt[c] = lambda x: f"{x:.2f}" if pd.notna(x) else ""
            elif c in ['Altura\nActual (cm)', 'Altura Adulta\nPredicha (cm)', 'Alt.(cm)', 'Alt.Pred']:
                fmt[c] = lambda x: f"{x:.1f}" if pd.notna(x) else ""
        return fmt

    # ==========================================
    # TAB 1: MATRIZ PLANTEL
    # ==========================================
    with tab_dep:
        st.markdown("<br>", unsafe_allow_html=True)
        col_tabla, col_grafico = st.columns([1.6, 1])
        with col_tabla:
            st.markdown("<h3 style='text-align: center; color: #0F172A; font-weight: 800; font-size: 2.2rem;'>MATRIZ ANTROPOMÉTRICA Y MADURATIVA</h3>", unsafe_allow_html=True)
            df_display = df_filtrado.rename(columns={
                'Nombre y Apellido': 'Nombre y\nApellido',
                'Edad_Decimal': 'Edad', 
                'Edad PHV': 'Edad\nPHV',
                'Altura de Pie': 'Altura\nActual (cm)',
                'Altura_Adulta_Predicha': 'Altura Adulta\nPredicha (cm)',
                'Gr.T': 'Velocidad de\nCrecimiento\n(Δ cm/año)',
                'M.O': 'Maturity Offset\n(Años al PHV)',
                'Fecha_Eval_Str': 'Últ.\nEval.'
            })
            cols_table = ['Nombre y\nApellido', 'Edad', 'Edad\nPHV', 'Altura\nActual (cm)', 'Altura Adulta\nPredicha (cm)', 'Velocidad de\nCrecimiento\n(Δ cm/año)', 'Maturity Offset\n(Años al PHV)', 'Últ.\nEval.']
            df_table = df_display.sort_values('Nombre y\nApellido').reindex(columns=cols_table)
            styled_df = df_table.style.format(generar_formato(df_table))
            render_html_table(styled_df, height="500px")

            # Proyección Dinámica de Estatura
            if jug_sel != "Todos" and not data_jug.empty:
                pah_val = data_jug['Altura_Adulta_Predicha'].values[0]
                if pd.notna(pah_val):
                    err_50 = data_jug['Error_KR_50'].values[0] if 'Error_KR_50' in data_jug.columns and pd.notna(data_jug['Error_KR_50'].values[0]) else 2.2
                    err_90 = data_jug['Error_KR_90'].values[0] if 'Error_KR_90' in data_jug.columns and pd.notna(data_jug['Error_KR_90'].values[0]) else 5.3
                    st.markdown(f"""
                    <div style="background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px; margin-top: 20px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                        <h4 style="color: #0F172A; margin-top: 0; font-family: 'Agency FB'; font-size: 1.8rem; letter-spacing: 0.5px;">PROYECCIÓN DE ESTATURA FINAL: {pah_val:.1f} cm</h4>
                        <div style="display: flex; gap: 15px; margin-bottom: 12px; flex-wrap: wrap;">
                            <div style="flex: 1; min-width: 200px; background: #E0F2FE; border-left: 5px solid #3B82F6; padding: 12px; border-radius: 6px;">
                                <p style="margin:0; font-size: 1.1rem; color: #1E3A8A; font-family: 'Agency FB';"><b>50% Probabilidad:</b></p>
                                <p style="margin:0; font-size: 1.5rem; font-weight: 900; color: #1D4ED8;">{pah_val-err_50:.1f} cm - {pah_val+err_50:.1f} cm</p>
                            </div>
                            <div style="flex: 1; min-width: 200px; background: #FEF3C7; border-left: 5px solid #F59E0B; padding: 12px; border-radius: 6px;">
                                <p style="margin:0; font-size: 1.1rem; color: #92400E; font-family: 'Agency FB';"><b>90% Probabilidad:</b></p>
                                <p style="margin:0; font-size: 1.5rem; font-weight: 900; color: #B45309;">{pah_val-err_90:.1f} cm - {pah_val+err_90:.1f} cm</p>
                            </div>
                        </div>
                        <p style="font-size: 0.95rem; color: #64748B; margin: 0; font-style: italic; line-height: 1.4;">
                        <b>NOTA:</b> La genética (estatura de los padres) define entre el 70% y el 85% de su altura final. El 15% al 30% restante dependerá de factores ambientales controlables como la nutrición, la calidad del sueño y la prevención de sobrecargas físicas.
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

        with col_grafico:
            st.markdown("<h3 style='text-align: center; color: #0F172A; font-weight: 800; font-size: 2.2rem;'>Distribución del Estatus Madurativo (% PAH)</h3>", unsafe_allow_html=True)
            df_bar = df_filtrado.dropna(subset=['% PHV']).sort_values('Nombre y Apellido')
            if not df_bar.empty:
                y_max = max(105, df_bar['% PHV'].max() * 1.05)
                bar_colors = ['#10B981' if v < 85 else ('#F59E0B' if v < 95 else '#EF4444') for v in df_bar['% PHV']]
                
                fig_bar = px.bar(df_bar, x='Nombre y Apellido', y='% PHV', labels={'% PHV': '% PAH'})
                fig_bar.update_traces(marker_color=bar_colors, hovertemplate='<b>%{x}</b><br>% PAH: %{y:.2f}%<extra></extra>')
                
                fig_bar.add_hline(y=85, line_dash="dash", line_color="#10B981", line_width=2, layer="above")
                fig_bar.add_hline(y=95, line_dash="dash", line_color="#991B1B", line_width=2, layer="above")
                
                for idx, row in df_bar.iterrows():
                    fig_bar.add_annotation(
                        x=row['Nombre y Apellido'], y=row['% PHV'], text=f"{row['% PHV']:.1f}%",
                        showarrow=False, yshift=15, bgcolor="rgba(255,255,255,0.85)", font=dict(size=18, color='#333', family='Agency FB')
                    )
                
                fig_bar.update_layout(yaxis_range=[60, y_max], plot_bgcolor='white', margin=dict(t=20, b=20), xaxis_title="", font=plotly_font_config, hoverlabel=plotly_hover_config)
                # FIX: Asignar el título del eje Y
                fig_bar.update_yaxes(title_text="% PAH", hoverformat=".2f", title_font=dict(size=20, weight='bold'))
                st.plotly_chart(fig_bar, use_container_width=True)
                
                # FIX: Leyenda HTML sin la frase introductoria, solo los cuadros de color
                st.markdown("""
                <div style='display: flex; justify-content: center; align-items: center; flex-wrap: wrap; gap: 8px; font-family: "Agency FB", sans-serif; font-size: 1.5rem; color: #333; margin-top: -15px;'>
                    <div style='display: flex; align-items: center;'><div style='width: 18px; height: 18px; background-color: #10B981; margin-right: 6px; border-radius: 3px; box-shadow: 1px 1px 3px rgba(0,0,0,0.2);'></div> Pre-PHV (&lt;85%) <span style='margin-left: 8px; color: #ccc;'>|</span></div>
                    <div style='display: flex; align-items: center;'><div style='width: 18px; height: 18px; background-color: #F59E0B; margin-right: 6px; border-radius: 3px; box-shadow: 1px 1px 3px rgba(0,0,0,0.2);'></div> Circa-PHV (85-95%) <span style='margin-left: 8px; color: #ccc;'>|</span></div>
                    <div style='display: flex; align-items: center;'><div style='width: 18px; height: 18px; background-color: #EF4444; margin-right: 6px; border-radius: 3px; box-shadow: 1px 1px 3px rgba(0,0,0,0.2);'></div> Post-PHV (&gt;95%)</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown(f"<h3 style='text-align: center; color: #0F172A; font-weight: 800; font-size: 2.2rem;'>Cinética de Crecimiento vs. Tiempo al PHV</h3>", unsafe_allow_html=True)
        
        df_plot = df_filtrado.dropna(subset=['M.O', 'Gr.T'])
        if not df_plot.empty:
            fig = px.scatter(df_plot, x='M.O', y='Gr.T', hover_name='Nombre y Apellido', hover_data={'Iniciales': True, 'M.O': ':.2f', 'Gr.T': ':.2f', 'Decision_Entrenamiento': True}, labels={'M.O': 'Tiempo al PHV (Años)', 'Gr.T': 'Velocidad de Crecimiento (cm/año)'})
            fig.update_traces(marker=dict(size=18, color='#3498DB', line=dict(width=2, color='white')))
            fig.add_hline(y=7.2, line_dash="dash", line_color="#EF4444", line_width=2, layer="below")
            fig.add_vline(x=0, line_dash="dash", line_color="#EF4444", line_width=2, layer="below")
            fig.update_layout(xaxis_range=[-3, 3], yaxis_range=[0, 20], plot_bgcolor='white', height=600, margin=dict(t=30, b=30), font=plotly_font_config, hoverlabel=plotly_hover_config)
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#EFEFEF', zeroline=False, title_font=dict(size=22, weight='bold'), title_text="Tiempo al PHV (Años)", hoverformat=".2f")
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#EFEFEF', zeroline=False, title_font=dict(size=22, weight='bold'), title_text="Velocidad de Crecimiento (cm/año)", hoverformat=".2f")
            st.plotly_chart(fig, use_container_width=True)
        elif not df_filtrado.empty and df_filtrado['Gr.T'].isna().all():
            st.info("Velocidad de crecimiento no disponible: se necesita al menos una medición previa separada por ≥0.25 años (aprox. 3 meses).")

    # ==========================================
    # TAB 2: PERFIL INDIVIDUAL
    # ==========================================
    with tab_perf:
        st.markdown("<br>", unsafe_allow_html=True)
        if not data_jug.empty:
            edad_val = data_jug['Edad_Decimal'].values[0]
            edad_phv_val = data_jug['Edad PHV'].values[0] if 'Edad PHV' in data_jug.columns else np.nan
            sexo_val = data_jug['Sexo_Norm'].values[0] if 'Sexo_Norm' in data_jug.columns else 'M'
            v_edad = f"{edad_val:.2f}" if pd.notna(edad_val) else "--"
            v_edad_phv = f"{edad_phv_val:.2f}" if pd.notna(edad_phv_val) else "--"
            v_etapa = data_processor.clasificar_ritmo_madurativo(edad_phv_val, sexo_val)
                
            alt_val = data_jug['Altura de Pie'].values[0]
            peso_val = data_jug['Peso'].values[0]
            v_alt = f"{alt_val:.1f}" if pd.notna(alt_val) else "--"
            v_peso = f"{peso_val:.2f}" if pd.notna(peso_val) else "--"
            grt = data_jug['Gr.T'].values[0]
            v_ritmo = f"{grt:.2f}" if pd.notna(grt) else "--"
            v_phv = data_jug['% PHV'].values[0] if not pd.isna(data_jug['% PHV'].values[0]) else 0
            v_grt = grt if not pd.isna(grt) else 0
        else:
            v_edad, v_edad_phv, v_etapa, v_alt, v_peso, v_ritmo = "--", "--", "--", "--", "--", "--"
            v_phv, v_grt, grt = 0, 0, np.nan 

        color_phv_gauge = "#10B981" if v_phv < 85 else ("#F59E0B" if v_phv < 95 else "#EF4444")
        if jug_sel == "Todos": color_phv_gauge = "#EBEBEB"

        col_left, col_right = st.columns([1.5, 1.2])
        with col_left:
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_edad}</p><p class='kpi-label'>Edad Cronológica</p></div>", unsafe_allow_html=True)
            c2.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_edad_phv}</p><p class='kpi-label'>Edad PHV</p></div>", unsafe_allow_html=True)
            c3.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_etapa}</p><p class='kpi-label'>Ritmo Madurativo</p></div>", unsafe_allow_html=True)
            c4, c5, c6 = st.columns(3)
            c4.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_alt}</p><p class='kpi-label'>Talla (cm)</p></div>", unsafe_allow_html=True)
            c5.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_peso}</p><p class='kpi-label'>Masa Corporal</p></div>", unsafe_allow_html=True)
            c6.markdown(f"<div class='kpi-card'><p class='kpi-val'>{v_ritmo}</p><p class='kpi-label'>Velocidad de Crecimiento (Δ cm/año)</p></div>", unsafe_allow_html=True)
            if (
                not data_jug.empty
                and 'Delta_Talla_Prev_cm' in data_jug.columns
                and pd.notna(data_jug['Delta_Talla_Prev_cm'].values[0])
            ):
                fecha_prev = data_jug['Fecha_Eval_Prev'].values[0]
                fecha_prev_str = pd.to_datetime(fecha_prev).strftime('%d/%m/%Y') if pd.notna(fecha_prev) else "--"
                meses_prev = data_jug['Meses_Desde_Prev'].values[0]
                delta_talla = data_jug['Delta_Talla_Prev_cm'].values[0]
                delta_peso = data_jug['Delta_Peso_Prev_kg'].values[0] if 'Delta_Peso_Prev_kg' in data_jug.columns else np.nan
                peso_text = f" | Peso {delta_peso:+.1f} kg" if pd.notna(delta_peso) else ""
                st.info(
                    f"Desde evaluación previa ({fecha_prev_str}), hace {meses_prev:.1f} meses: "
                    f"Talla {delta_talla:+.1f} cm{peso_text}"
                )

        with col_right:
            g1, g2 = st.columns(2)
            f1 = "white" if jug_sel == "Todos" else "#0F172A"
            f2 = "white" if (jug_sel == "Todos" or pd.isna(grt)) else "#0F172A"
            with g1:
                # FIX: <br> explícito en los títulos de Indicators para envolver la frase larga
                fig1 = go.Figure(go.Indicator(mode="gauge+number", value=v_phv, number={'font': {'size': 60, 'color': f1, 'family': 'Agency FB'}, 'valueformat': '.1f'}, domain={'x': [0, 1], 'y': [0, 1]}, title={'text': "Estatus Madurativo<br>(% PAH)", 'font': {'size': 20, 'color': '#7f8c8d', 'weight': 'bold', 'family': 'Agency FB'}}, gauge={'axis': {'range': [80, 100], 'tickwidth': 2, 'tickfont': {'size': 18, 'family': 'Agency FB'}}, 'bar': {'color': color_phv_gauge, 'thickness': 0.35}}))
                fig1.update_layout(height=320, margin=dict(l=40, r=40, t=90, b=20), font=plotly_font_config)
                st.plotly_chart(fig1, use_container_width=True)
            with g2:
                color_aguja = "rgba(0,0,0,0)" if pd.isna(grt) or jug_sel == "Todos" else "#0F172A"
                # FIX: Rango rojo de la velocidad de crecimiento inicia en 7.2
                fig2 = go.Figure(go.Indicator(mode="gauge+number", value=v_grt, number={'font': {'size': 60, 'color': f2, 'family': 'Agency FB'}, 'valueformat': '.2f'}, domain={'x': [0, 1], 'y': [0, 1]}, title={'text': "Velocidad de Crecimiento<br>(Δ cm/año)", 'font': {'size': 20, 'color': '#7f8c8d', 'weight': 'bold', 'family': 'Agency FB'}}, gauge={'axis': {'range': [0, 15], 'tickwidth': 2, 'tickfont': {'size': 18, 'family': 'Agency FB'}}, 'bar': {'color': color_aguja, 'thickness': 0.35}, 'steps': [{'range': [0, 5], 'color': "#10B981"}, {'range': [5, 7.2], 'color': "#F59E0B"}, {'range': [7.2, 15], 'color': "#EF4444"}]}))
                fig2.update_layout(height=320, margin=dict(l=40, r=40, t=90, b=20), font=plotly_font_config)
                st.plotly_chart(fig2, use_container_width=True)

        st.markdown("<h3 style='text-align: center; color: #0F172A; margin-top: 30px; font-weight: 800; font-size: 2.2rem;'>Cinética de Crecimiento vs. Edad Cronológica</h3>", unsafe_allow_html=True)
        df_hist_plot = df_historico.dropna(subset=['Edad_Decimal', 'Altura de Pie']).copy()
        if jug_sel != "Todos":
            df_hist_plot = df_hist_plot[df_hist_plot['DNI'].astype(str) == str(selected_dni)]
        else:
            if pos_sel != "Todos": df_hist_plot = df_hist_plot[df_hist_plot['Posicion'] == pos_sel]
            if cat_sel != "Todos": df_hist_plot = df_hist_plot[df_hist_plot['Categoria'] == cat_sel]
        if 'Edad PHV' in df_hist_plot.columns:
            df_hist_plot['Edad PHV'] = df_hist_plot['Edad PHV'].round(2)
        df_hist_plot['Etapa'] = df_hist_plot.apply(
            lambda row: data_processor.clasificar_ritmo_madurativo(
                row['Edad PHV'],
                row['Sexo_Norm'] if 'Sexo_Norm' in df_hist_plot.columns else 'M',
            ),
            axis=1,
        )
        fig3 = px.scatter(df_hist_plot, x='Edad_Decimal', y='Altura de Pie', color='Etapa', color_discrete_map={'Temprano': '#EF4444', 'Normal': '#10B981', 'Tardío': '#F59E0B'}, hover_name='Nombre y Apellido', labels={'Edad_Decimal': 'Edad Cronológica (Años)', 'Altura de Pie': 'Talla (cm)'})
        fig3.update_traces(marker=dict(size=18, line=dict(width=2, color='white')))
        fig3.update_layout(plot_bgcolor='white', height=500, margin=dict(t=30, b=30), legend_title_text='Ritmo Madurativo', legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=22)), font=plotly_font_config, hoverlabel=plotly_hover_config)
        fig3.update_xaxes(showgrid=True, gridcolor='#EFEFEF', title_font=dict(size=22, weight='bold'), hoverformat=".2f")
        fig3.update_yaxes(showgrid=True, gridcolor='#EFEFEF', title_font=dict(size=22, weight='bold'), hoverformat=".2f")
        st.plotly_chart(fig3, use_container_width=True)

    # ==========================================
    # TAB 3: MONITOR DE MADURACIÓN
    # ==========================================
    with tab_con:
        st.markdown("<br>", unsafe_allow_html=True)
        def color_mo(val):
            if pd.isna(val): return ''
            if val < -2: return 'background-color: #10B981; color: black; font-weight:bold;'
            if val < -1: return 'background-color: #F59E0B; color: black; font-weight:bold;'
            if val <= 1: return 'background-color: #EF4444; color: white; font-weight:bold;'
            if val < 2: return 'background-color: #E67E22; color: white; font-weight:bold;'
            return 'background-color: #10B981; color: black; font-weight:bold;'
        def color_gt(val):
            if pd.isna(val): return ''
            if val < 5: return 'background-color: #10B981; color: black; font-weight:bold;'
            if val < 7.2: return 'background-color: #F59E0B; color: black; font-weight:bold;'
            if val < 9: return 'background-color: #EF4444; color: white; font-weight:bold;'
            return 'background-color: #8E0000; color: white; font-weight:bold;'
        def color_phv_table(val):
            if pd.isna(val) or val == "": return ''
            try:
                v = float(val)
                if v < 85: return 'background-color: #10B981; color: black; font-weight:bold;'
                if v < 95: return 'background-color: #F59E0B; color: black; font-weight:bold;'
                return 'background-color: #EF4444; color: white; font-weight:bold;'
            except:
                return ''

        col1, col2, col3 = st.columns(3)
        title_style = "<div style='height: 90px; display: flex; align-items: flex-end; justify-content: center; margin-bottom: 10px;'><h4 style='margin:0; text-align: center; color: #0F172A; font-weight: 800; font-family: \"Agency FB\"; font-size: 1.6rem; line-height: 1.1;'>{}</h4></div>"
        
        with col1:
            st.markdown(title_style.format("Ventana Crítica:<br>Fase Circa - PHV"), unsafe_allow_html=True)
            df_t1 = df_filtrado[['Nombre y Apellido', 'Edad_Decimal', 'Edad PHV', 'M.O']].copy()
            df_t1['Abs_MO'] = df_t1['M.O'].abs()
            df_t1_disp = df_t1.sort_values(
                ['Abs_MO', 'Nombre y Apellido'],
                na_position='last',
            ).drop(columns=['Abs_MO']).rename(columns={'Nombre y Apellido': 'Nombre y\nApellido', 'Edad_Decimal': 'Edad', 'Edad PHV': 'Edad\nPHV', 'M.O': 'Maturity Offset\n(Años al PHV)'})
            render_html_table(df_t1_disp.style.map(color_mo, subset=['Maturity Offset\n(Años al PHV)']).format(generar_formato(df_t1_disp)), height="600px")
            
        with col2:
            st.markdown(title_style.format("Estatus Madurativo:<br>(% PAH)"), unsafe_allow_html=True)
            df_t2 = df_filtrado.dropna(subset=['% PHV'])[['Nombre y Apellido', 'Edad_Decimal', 'Edad PHV', '% PHV', 'M.O', 'Gr.T']].copy()
            df_t2_disp = df_t2.sort_values('Nombre y Apellido').rename(columns={'Nombre y Apellido': 'Nombre y\nApellido', 'Edad_Decimal': 'Edad', 'Edad PHV': 'Edad\nPHV', '% PHV': '%\nPAH', 'M.O': 'Maturity Offset\n(Años al PHV)', 'Gr.T': 'Velocidad de\nCrecimiento\n(Δ cm/año)'})
            
            if df_t2_disp.empty:
                st.markdown("""
                <div style='display: flex; justify-content: center; align-items: center; height: 150px; border: 2px dashed #BDC3C7; border-radius: 10px; background-color: #F8F9FA; margin-top: 10px;'>
                    <p style='color: #7F8C8D; font-family: "Agency FB"; font-size: 1.5rem; margin: 0; text-align: center;'>Sin datos disponibles de % PAH</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                styled_t2 = df_t2_disp.style.map(color_phv_table, subset=['%\nPHA']).format(generar_formato(df_t2_disp))
                render_html_table(styled_t2, height="600px")
            
        with col3:
            st.markdown(title_style.format("Alerta Neuromuscular:<br>Máxima Velocidad de Crecimiento<br>(Δ cm/año)"), unsafe_allow_html=True)
            df_t3 = df_filtrado[['Nombre y Apellido', 'Edad_Decimal', 'M.O', 'Gr.T']].copy()
            df_t3_disp = df_t3.sort_values('Nombre y Apellido').rename(columns={'Nombre y Apellido': 'Nombre y\nApellido', 'Edad_Decimal': 'Edad', 'M.O': 'Maturity Offset\n(Años al PHV)', 'Gr.T': 'Velocidad de\nCrecimiento\n(Δ cm/año)'})
            render_html_table(df_t3_disp.style.map(color_gt, subset=['Velocidad de\nCrecimiento\n(Δ cm/año)']).format(generar_formato(df_t3_disp)), height="600px")

        st.markdown("<h3 style='text-align: center; color: #0F172A; margin-top: 40px; font-weight: 800; font-size: 2.2rem;'>Matriz Bivariada: Cinética de Crecimiento vs. Tiempo al PHV</h3>", unsafe_allow_html=True)
        df_plot2 = df_filtrado.dropna(subset=['M.O', 'Gr.T'])
        if not df_plot2.empty:
            fig_c = px.scatter(df_plot2, x='M.O', y='Gr.T', hover_name='Nombre y Apellido', hover_data={'Iniciales': True, 'M.O': ':.2f', 'Gr.T': ':.2f', 'Decision_Entrenamiento': True}, labels={'M.O': 'Tiempo al PHV (Años)', 'Gr.T': 'Velocidad de Crecimiento (cm/año)'})
            fig_c.update_traces(marker=dict(size=16, color='#95A5A6', line=dict(width=1, color='white')))
            fig_c.add_hline(y=7.2, line_dash="dash", line_color="#EF4444", line_width=2)
            fig_c.add_vline(x=0, line_dash="dash", line_color="#EF4444", line_width=2)
            fig_c.update_layout(xaxis_range=[-3, 3], yaxis_range=[0, 20], plot_bgcolor='white', height=550, font=plotly_font_config, hoverlabel=plotly_hover_config)
            fig_c.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#EFEFEF', zeroline=False, title_text="Tiempo al PHV (Años)", title_font=dict(size=20, weight='bold'), hoverformat=".2f")
            fig_c.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#EFEFEF', zeroline=False, title_text="Velocidad de Crecimiento (Δ cm/año)", title_font=dict(size=20, weight='bold'), hoverformat=".2f")
            st.plotly_chart(fig_c, use_container_width=True)
        elif not df_filtrado.empty and df_filtrado['Gr.T'].isna().all():
            st.info("Velocidad de crecimiento no disponible: se necesita al menos una medición previa separada por ≥0.25 años (aprox. 3 meses).")

    # ==========================================
    # TAB 4: ESTRATEGIA DE ENTRENAMIENTO
    # ==========================================
    with tab_est:
        st.markdown("<br>", unsafe_allow_html=True)
        
        if jug_sel == "Todos" or data_jug.empty:
            st.markdown("""
            <div style='display: flex; justify-content: center; align-items: center; height: 300px; border: 2px dashed #BDC3C7; border-radius: 10px; background-color: #F8F9FA;'>
                <p style='color: #7F8C8D; font-family: "Agency FB"; font-size: 2rem; margin: 0; text-align: center;'>⚠️ Selecciona un jugador específico en la barra superior para generar su estrategia de entrenamiento personalizada.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            mo_val = data_jug['M.O'].values[0]
            guidance = data_processor.build_training_guidance(
                mo_val,
                data_jug['Gr.T'].values[0],
                data_jug['% PHV'].values[0],
            )
            fase = guidance['fase']
            mo_text = "--" if pd.isna(mo_val) else f"{mo_val:.2f}"
            phv_val = data_jug['% PHV'].values[0]
            phv_text = "--" if pd.isna(phv_val) else f"{phv_val:.1f}%"

            st.markdown(f"""
            <div style="background-color: {guidance['fase_hex']}20; border-left: 8px solid {guidance['fase_hex']}; padding: 20px; border-radius: 10px; margin-bottom: 25px;">
                <h3 style="color: {guidance['fase_hex']}; font-size: 2.2rem; font-weight: 900; margin-top: 0; margin-bottom: 5px;">ESTATUS BIOLÓGICO: {html.escape(fase)}</h3>
                <p style="font-size: 1.3rem; color: #333; font-family: 'Agency FB'; margin-bottom: 0;"><b>Años al pico de crecimiento:</b> {mo_text} | <b>Estatura adulta estimada:</b> {phv_text}</p>
            </div>
            
            <div style="background-color: #F8F9FA; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; margin-bottom: 25px;">
                <h4 style="color: #0F172A; font-size: 1.8rem; font-weight: 800; margin-top: 0; margin-bottom: 10px;">TASA DE CRECIMIENTO Y CUIDADO FÍSICO</h4>
                <p style="font-size: 1.3rem; color: #333; font-family: 'Agency FB'; margin-bottom: 15px;"><b>Perfil de riesgo:</b> {html.escape(guidance['riesgo_resumen'])}</p>
                <p style="font-size: 1.3rem; font-family: 'Agency FB'; margin-bottom: 0; color: {guidance['alerta_hex']};"><b>{html.escape(guidance['alerta_titulo'])}</b> - {html.escape(guidance['alerta_texto'])}</p>
            </div>
            """, unsafe_allow_html=True)

            c1, c2 = st.columns(2)
            with c1:
                focus_items = "".join(
                    f"<li><b>{html.escape(label.upper())}:</b> {html.escape(text)}</li>"
                    for label, text in guidance['foco_condicional'].items()
                )
                st.markdown(f"""
                <div class="kpi-card" style="height: 100%; border-left-color: #3B82F6;">
                    <h4 style="color: #0F172A; font-size: 1.8rem; font-weight: 800; margin-top: 0; margin-bottom: 15px;">FOCO CONDICIONAL</h4>
                    <div style="font-size: 1.25rem; color: #475569; font-family: 'Agency FB'; line-height: 1.4;">
                        <ul>{focus_items}</ul>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                technical_items = "".join(
                    f"""<li style="margin-bottom: 12px;">
                        <span style="display: block; color: #1D4ED8; font-weight: 700;">{html.escape(subtitle)}</span>
                        <span style="display: block; text-align: justify;">{html.escape(description)}</span>
                    </li>"""
                    for subtitle, description in guidance['foco_tecnico']
                )
                st.markdown(f"""
                <div class="kpi-card" style="height: 100%; border-left-color: #3B82F6;">
                    <h4 style="color: #0F172A; font-size: 1.8rem; font-weight: 800; margin-top: 0; margin-bottom: 15px;">FOCO TÉCNICO-TÁCTICO</h4>
                    <div style="font-size: 1.25rem; color: #475569; font-family: 'Agency FB'; line-height: 1.4; text-align: justify;">
                        <ul>{technical_items}</ul>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            zones = "".join(
                f"<li>{html.escape(text)}</li>" for text in guidance['prevencion_zonas']
            )
            practical = "".join(
                f"<li>{html.escape(text)}</li>" for text in guidance['prevencion_pautas']
            )
            semaphore_cards = "".join(
                f"""<div style="flex: 1; min-width: 220px; background: rgb{item['rgb_fill']}; border-left: 7px solid rgb{item['accent_rgb']}; border-radius: 10px; padding: 16px; margin: 6px;">
                    <h4 style="margin: 0 0 8px; color: rgb{item['rgb_txt']}; font-size: 1.5rem;">{item['nombre']}</h4>
                    <p style="margin: 0; color: #334155; font-size: 1.15rem;">{html.escape(item['texto'])}</p>
                </div>"""
                for item in guidance['semaforo']
            )
            st.markdown(f"""
            <section class="kpi-card" style="border-left-color: #10B981;">
                <h3 style="color: #0F172A; text-align: center; font-size: 2rem; margin-top: 0;">CUIDADO FÍSICO Y PREVENCIÓN DE LESIONES DE CRECIMIENTO</h3>
                <div style="display: flex; flex-wrap: wrap; gap: 18px;">
                    <div style="flex: 1; min-width: 300px;">
                        <h4 style="color: #0F172A; font-size: 1.6rem;">Zonas más sensibles en esta etapa</h4>
                        <ul style="font-size: 1.15rem; color: #475569;">{zones}</ul>
                    </div>
                    <div style="flex: 1; min-width: 300px;">
                        <h4 style="color: #0F172A; font-size: 1.6rem;">Recomendaciones de carga y seguimiento</h4>
                        <ul style="font-size: 1.15rem; color: #475569;">{practical}</ul>
                    </div>
                </div>
                <h4 style="color: #0F172A; text-align: center; font-size: 1.6rem;">Guía rápida ante molestias</h4>
                <div style="display: flex; flex-wrap: wrap; justify-content: center;">{semaphore_cards}</div>
            </section>
            """, unsafe_allow_html=True)
