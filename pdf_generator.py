import os
import urllib.request
from fpdf import FPDF
from io import BytesIO
import requests
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
import time
import gc
import data_processor

if not os.path.exists("Agency.ttf"):
    try:
        urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/teko/Teko-Medium.ttf", "Agency.ttf")
    except:
        pass

try:
    pio.kaleido.scope.mathjax = None
    current_args = list(pio.kaleido.scope.chromium_args)
    flags = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--single-process", "--disable-software-rasterizer"]
    for flag in flags:
        if flag not in current_args:
            current_args.append(flag)
    pio.kaleido.scope.chromium_args = tuple(current_args)
except Exception:
    pass

def safe_render_fig(fig):
    last_error = ""
    for attempt in range(3):
        try:
            gc.collect()
            time.sleep(0.5) 
            return fig.to_image(format="png", scale=1.5)
        except Exception as e:
            last_error = str(e)
            time.sleep(1.5)
    raise Exception(f"Kaleido Error: {last_error}")

def create_pdf(jug_sel, data_jug, df_filtrado, df_historico):
    data_jug = data_jug.copy()
    df_filtrado = df_filtrado.copy()
    df_historico = df_historico.copy()
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    
    for col in ['M.O', 'Gr.T', '% PHV', 'Edad_Decimal', 'Edad PHV']:
        if col in df_filtrado.columns:
            df_filtrado[col] = df_filtrado[col].round(2)
        if col in data_jug.columns:
            data_jug[col] = data_jug[col].round(2)
        if col in df_historico.columns:
            df_historico[col] = df_historico[col].round(2)
            
    if os.path.exists("Agency.ttf"):
        pdf.add_font("Agency", "", "Agency.ttf")
        font_name = "Agency"
    else:
        font_name = "Arial"

    def latin1_safe(text):
        return str(text).encode("latin-1", errors="replace").decode("latin-1")

    def safe_text(text):
        return latin1_safe(text) if font_name == "Arial" else str(text)
    
    def add_page_header(title):
        pdf.add_page()
        try:
            pdf.image("LogoDaniel Peso.png", x=155, y=10, w=45)
        except:
            pass
        pdf.set_font(font_name, "", 26)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 15, safe_text("Reporte Bio-Banding"), ln=True, align="L")
        pdf.set_font(font_name, "", 17 if len(title) > 55 else 20)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 10, safe_text(title), ln=True, align="L")
        pdf.ln(5)

    # =========================================================
    # PÁGINA 1: PERFIL INDIVIDUAL
    # =========================================================
    fecha_str = (
        data_jug['Fecha_Eval_Str'].values[0]
        if not data_jug.empty and 'Fecha_Eval_Str' in data_jug.columns
        and pd.notna(data_jug['Fecha_Eval_Str'].values[0])
        else ""
    )
    titulo_perfil = f"Perfil Individual: {safe_text(jug_sel)}"
    if fecha_str:
        titulo_perfil += f" | Eval.: {fecha_str}"
    add_page_header(titulo_perfil)
    
    url_foto = data_jug['URLFOTO'].values[0] if 'URLFOTO' in data_jug.columns and not data_jug.empty else None
    if pd.notna(url_foto):
        try:
            photo_bytes = data_processor.get_image_bytes(url_foto)
            if photo_bytes:
                pdf.image(BytesIO(photo_bytes.getvalue()), x=90, y=42, w=30)
        except:
            pass

    pdf.set_y(80) 
    
    if not data_jug.empty:
        edad_val = data_jug['Edad_Decimal'].values[0]
        v_edad = f"{edad_val:.2f}" if pd.notna(edad_val) else "--"
        
        if 'Edad PHV' in data_jug.columns and pd.notna(data_jug['Edad PHV'].values[0]):
            e_phv = data_jug['Edad PHV'].values[0]
            v_edad_phv = f"{e_phv:.2f}"
            sexo_val = data_jug['Sexo_Norm'].values[0] if 'Sexo_Norm' in data_jug.columns else 'M'
            v_etapa = data_processor.clasificar_ritmo_madurativo(e_phv, sexo_val)
        else:
            v_edad_phv = "--"
            v_etapa = "--"
            
        alt_val = data_jug['Altura de Pie'].values[0]
        v_alt = f"{alt_val:.1f}" if pd.notna(alt_val) else "--"
        peso_val = data_jug['Peso'].values[0]
        v_peso = f"{peso_val:.2f}" if pd.notna(peso_val) else "--"
        grt = data_jug['Gr.T'].values[0]
        v_ritmo = f"{grt:.2f}" if pd.notna(grt) else "--"
        v_phv = data_jug['% PHV'].values[0] if pd.notna(data_jug['% PHV'].values[0]) else 0
        v_grt = grt if pd.notna(grt) else 0
    else:
        v_edad, v_edad_phv, v_etapa, v_alt, v_peso, v_ritmo, v_phv, v_grt = "--", "--", "--", "--", "--", "--", 0, 0
        grt = np.nan

    def draw_kpi(x, y, label, value, font_size=10):
        pdf.set_xy(x, y)
        pdf.set_fill_color(248, 249, 250)
        pdf.set_draw_color(59, 130, 246) 
        pdf.cell(55, 18, "", border=1, fill=True)
        pdf.set_xy(x, y+2)
        pdf.set_font(font_name, "", 22)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(55, 8, safe_text(value), align="C")
        pdf.set_xy(x, y+10)
        pdf.set_font(font_name, "", font_size)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(55, 8, safe_text(label), align="C")

    draw_kpi(15, 80, "EDAD CRONOLÓGICA", v_edad)
    draw_kpi(77.5, 80, "EDAD PHV", v_edad_phv)
    draw_kpi(140, 80, "RITMO MADURATIVO", v_etapa)
    draw_kpi(15, 103, "TALLA (CM)", v_alt)
    draw_kpi(77.5, 103, "MASA CORPORAL", v_peso)
    draw_kpi(140, 103, "VELOCIDAD DE CRECIMIENTO (CM/AÑO)", v_ritmo, font_size=7.5)

    color_phv = "#10B981" if v_phv < 85 else ("#F59E0B" if v_phv < 95 else "#EF4444")
    fig_g = go.Figure()
    fig_g.add_trace(go.Indicator(mode="gauge+number", value=v_phv, domain={'x': [0, 0.45], 'y': [0, 1]}, title={'text': "Estatus Madurativo<br>(% PAH)", 'font': {'size': 20, 'family': 'Agency FB'}}, gauge={'axis': {'range': [80, 100]}, 'bar': {'color': color_phv}}))
    grt_mode = "gauge" if pd.isna(grt) else "gauge+number"
    grt_needle_color = "rgba(0,0,0,0)" if pd.isna(grt) else "black"
    fig_g.add_trace(go.Indicator(mode=grt_mode, value=v_grt, number={'font': {'size': 20, 'family': 'Agency FB'}} if pd.notna(grt) else None, domain={'x': [0.55, 1], 'y': [0, 1]}, title={'text': "Velocidad de Crecimiento<br>(cm/año)", 'font': {'size': 20, 'family': 'Agency FB'}}, gauge={'axis': {'range': [0, 15]}, 'bar': {'color': grt_needle_color}, 'steps': [{'range': [0, 5], 'color': "#10B981"}, {'range': [5, 7.2], 'color': "#F59E0B"}, {'range': [7.2, 15], 'color': "#EF4444"}]}))
    fig_g.update_layout(width=900, height=350, margin=dict(l=60, r=60, t=80, b=30))
    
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
        meses_text = f"{meses_prev:.1f} meses" if pd.notna(meses_prev) else "-- meses"
        pdf.set_fill_color(239, 246, 255)
        pdf.set_text_color(30, 58, 138)
        pdf.set_font(font_name, "", 9.5)
        pdf.rect(10, 122.5, 190, 5.5, style="F")
        pdf.set_xy(10, 122.5)
        pdf.cell(
            190, 5.5,
            safe_text(f"Desde eval. previa ({fecha_prev_str}): Talla {delta_talla:+.1f} cm{peso_text} ({meses_text})"),
            align="C",
        )
    img_g_bytes = safe_render_fig(fig_g)
    pdf.image(BytesIO(img_g_bytes), x=10, y=130, w=190)

    if not data_jug.empty and 'DNI' in data_jug.columns:
        selected_dni = data_jug['DNI'].iloc[0]
        df_hist_plot = df_historico[df_historico['DNI'].astype(str) == str(selected_dni)]
    elif not data_jug.empty:
        df_hist_plot = df_historico[df_historico['Nombre y Apellido'] == jug_sel]
    else:
        df_hist_plot = df_historico.iloc[0:0]
    if not df_hist_plot.empty:
        fig_hist = px.scatter(df_hist_plot, x='Edad_Decimal', y='Altura de Pie', title="Cinética de Crecimiento vs. Edad Cronológica")
        fig_hist.update_traces(marker=dict(size=20, color='#3B82F6'))
        fig_hist.update_layout(width=960, height=380, title_x=0.5, plot_bgcolor='white', margin=dict(l=60, r=50, t=50, b=60), font=dict(size=16, family='Agency FB'))
        fig_hist.update_xaxes(showgrid=True, gridcolor='#EFEFEF', title="Edad Cronológica (Años)")
        fig_hist.update_yaxes(showgrid=True, gridcolor='#EFEFEF', title="Talla (cm)")
        
        img_hist_bytes = safe_render_fig(fig_hist)
        pdf.image(BytesIO(img_hist_bytes), x=10, y=205, w=190)

    # =========================================================
    # PÁGINA 2: MONITOR DE MADURACIÓN
    # =========================================================
    add_page_header("Monitor de Maduración")
    
    pdf.set_y(50)
    pdf.set_font(font_name, "", 14)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(60, 6, "Ventana Crítica: Circa-PHV", border=0, align="C")
    pdf.cell(5, 6, "", border=0)
    pdf.cell(60, 6, "Estatus Madurativo (% PAH)", border=0, align="C")
    pdf.cell(5, 6, "", border=0)
    pdf.cell(60, 6, "Alerta Neuromuscular", border=0, ln=True, align="C")
    
    pdf.set_font(font_name, "", 12)
    pdf.set_fill_color(240, 240, 240)
    pdf.set_text_color(0,0,0)
    
    pdf.cell(45, 6, "Nombre", border=1, fill=True)
    pdf.cell(15, 6, "M.O", border=1, align="C", fill=True)
    pdf.cell(5, 6, "", border=0)
    pdf.cell(45, 6, "Nombre", border=1, fill=True)
    pdf.cell(15, 6, "% PAH", border=1, align="C", fill=True)
    pdf.cell(5, 6, "", border=0)
    pdf.cell(45, 6, "Nombre", border=1, fill=True)
    pdf.cell(15, 6, "Cm/Año", border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font(font_name, "", 12)
    df_t1 = df_filtrado.copy()
    df_t1['Abs_MO'] = df_t1['M.O'].abs()
    
    top_phv = df_t1.sort_values('Abs_MO').head(1)[['Nombre y Apellido', 'M.O']]
    top_siguen = df_filtrado.dropna(subset=['% PHV']).sort_values('Nombre y Apellido').head(1)[['Nombre y Apellido', '% PHV']]
    top_crec = df_filtrado.sort_values('Gr.T', ascending=False).head(1)[['Nombre y Apellido', 'Gr.T']]
    
    for i in range(1):
        n1 = str(top_phv.iloc[i,0])[:22] if i < len(top_phv) else ""
        val1 = top_phv.iloc[i,1] if i < len(top_phv) else np.nan
        v1 = f"{val1:.2f}" if pd.notna(val1) else ""
        
        n2 = str(top_siguen.iloc[i,0])[:22] if i < len(top_siguen) else ""
        val2 = top_siguen.iloc[i,1] if i < len(top_siguen) else np.nan
        v2 = f"{val2:.2f}" if pd.notna(val2) else ""
        
        n3 = str(top_crec.iloc[i,0])[:22] if i < len(top_crec) else ""
        val3 = top_crec.iloc[i,1] if i < len(top_crec) else np.nan
        v3 = f"{val3:.2f}" if pd.notna(val3) else ""
        
        pdf.cell(45, 6, safe_text(n1), border=1)
        if v1 != "":
            if val1 < -2: pdf.set_fill_color(16, 185, 129); pdf.set_text_color(0,0,0)
            elif val1 < -1: pdf.set_fill_color(245, 158, 11); pdf.set_text_color(0,0,0)
            elif val1 <= 1: pdf.set_fill_color(239, 68, 68); pdf.set_text_color(255,255,255)
            elif val1 < 2: pdf.set_fill_color(230, 126, 34); pdf.set_text_color(255,255,255)
            else: pdf.set_fill_color(16, 185, 129); pdf.set_text_color(0,0,0)
            pdf.cell(15, 6, v1, border=1, align="C", fill=True)
        else:
            pdf.cell(15, 6, v1, border=1, align="C")
        pdf.set_fill_color(240, 240, 240); pdf.set_text_color(0, 0, 0)
        pdf.cell(5, 6, "", border=0)
        
        pdf.cell(45, 6, safe_text(n2), border=1)
        if v2 != "":
            val_num = float(v2)
            if val_num < 85:
                pdf.set_fill_color(16, 185, 129) 
                pdf.set_text_color(0, 0, 0)
            elif val_num < 95:
                pdf.set_fill_color(245, 158, 11) 
                pdf.set_text_color(0, 0, 0)
            else:
                pdf.set_fill_color(239, 68, 68) 
                pdf.set_text_color(255, 255, 255)
            pdf.cell(15, 6, v2, border=1, align="C", fill=True)
            pdf.set_fill_color(240, 240, 240); pdf.set_text_color(0, 0, 0)
        else:
            pdf.cell(15, 6, v2, border=1, align="C")
            
        pdf.cell(5, 6, "", border=0)
        pdf.cell(45, 6, safe_text(n3), border=1)
        if v3 != "":
            if val3 < 5: pdf.set_fill_color(16, 185, 129); pdf.set_text_color(0,0,0)
            elif val3 < 7.2: pdf.set_fill_color(245, 158, 11); pdf.set_text_color(0,0,0)
            elif val3 < 9: pdf.set_fill_color(239, 68, 68); pdf.set_text_color(255,255,255)
            else: pdf.set_fill_color(142, 0, 0); pdf.set_text_color(255,255,255)
            pdf.cell(15, 6, v3, border=1, align="C", fill=True)
        else:
            pdf.cell(15, 6, v3, border=1, align="C")
        pdf.set_fill_color(240, 240, 240); pdf.set_text_color(0, 0, 0)
        pdf.ln()

    if jug_sel != "Todos" and not data_jug.empty:
        pah_val = data_jug['Altura_Adulta_Predicha'].values[0]
        if pd.notna(pah_val):
            err_50 = data_jug['Error_KR_50'].values[0] if 'Error_KR_50' in data_jug.columns and pd.notna(data_jug['Error_KR_50'].values[0]) else 2.2
            err_90 = data_jug['Error_KR_90'].values[0] if 'Error_KR_90' in data_jug.columns and pd.notna(data_jug['Error_KR_90'].values[0]) else 5.3
            pdf.ln(4)
            pdf.set_font(font_name, "", 18)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(0, 8, safe_text(f"Proyección de Estatura Final: {pah_val:.1f} cm"), ln=True, align="L")
            pdf.ln(2)
            
            pdf.set_font(font_name, "", 14)
            pdf.set_fill_color(224, 242, 254)
            pdf.set_text_color(30, 58, 138)
            pdf.cell(0, 8, safe_text(f"  >> 50% Probabilidad: {pah_val-err_50:.1f} cm  -  {pah_val+err_50:.1f} cm"), border=0, ln=True, fill=True, align="L")
            pdf.ln(1)
            
            pdf.set_fill_color(254, 243, 199)
            pdf.set_text_color(146, 64, 14)
            pdf.cell(0, 8, safe_text(f"  >> 90% Probabilidad: {pah_val-err_90:.1f} cm  -  {pah_val+err_90:.1f} cm"), border=0, ln=True, fill=True, align="L")
            
            pdf.ln(3)
            pdf.set_font(font_name, "", 11)
            pdf.set_text_color(100, 100, 100)
            pdf.multi_cell(0, 5, safe_text("NOTA: La genética (estatura de los padres) define entre el 70% y el 85% de su altura final. El 15% al 30% restante dependerá de factores ambientales controlables como la nutrición, la calidad del sueño y la prevención de sobrecargas físicas."), border=0, align="L")
            pdf.ln(3)

    df_plot = df_filtrado.dropna(subset=['M.O'])
    if not df_plot.empty:
        fig_g1 = px.scatter(df_plot, x='M.O', y='Gr.T', title="Matriz Bivariada: Cinética de Crecimiento vs. Tiempo al PHV")
        fig_g1.update_traces(marker=dict(size=16, color='#3B82F6', line=dict(width=1, color='white')))
        fig_g1.add_hline(y=7.2, line_dash="dash", line_color="#EF4444", line_width=2)
        fig_g1.add_vline(x=0, line_dash="dash", line_color="#EF4444", line_width=2)
        fig_g1.update_layout(width=960, height=480, title_x=0.5, plot_bgcolor='white', margin=dict(l=60, r=50, t=50, b=60), font=dict(size=16, family='Agency FB'), xaxis_range=[-3, 3], yaxis_range=[0, 20])
        fig_g1.update_xaxes(showgrid=True, gridcolor='#EFEFEF', title="Tiempo al PHV (Años)")
        fig_g1.update_yaxes(showgrid=True, gridcolor='#EFEFEF', title="Velocidad de Crecimiento (cm/año)")
        
        img_g1_bytes = safe_render_fig(fig_g1)
        y_pos = max(128, pdf.get_y() + 4)
        if y_pos + 90 > 297:
            add_page_header("Monitor de Maduración")
            y_pos = pdf.get_y()
        pdf.image(BytesIO(img_g1_bytes), x=10, y=y_pos, w=190)

    # =========================================================
    # PÁGINA 3: MONITOR DE MADURACIÓN Y ESTRATEGIA
    # =========================================================
    add_page_header("Monitor de Maduración y Estrategia")
    pdf.set_auto_page_break(False)
    pdf.c_margin = 0

    df_bar = df_filtrado.dropna(subset=['% PHV']).sort_values('Nombre y Apellido')
    if not df_bar.empty:
        y_max = max(105, df_bar['% PHV'].max() * 1.05)
        colors_b = ['#10B981' if val < 85 else ('#F59E0B' if val < 95 else '#EF4444') for val in df_bar['% PHV']]
        fig_b = px.bar(df_bar, x='Nombre y Apellido', y='% PHV', title="Distribución del Estatus Madurativo (% PAH)", labels={'% PHV': '% PAH'})
        fig_b.update_traces(marker_color=colors_b, texttemplate='%{y:.1f}%', textposition='outside')
        fig_b.add_trace(go.Scatter(x=[0, 1], y=[85, 85], xaxis='x2', mode='lines', line=dict(color='#10B981', width=2, dash='dash'), showlegend=False, hoverinfo='skip'))
        fig_b.add_trace(go.Scatter(x=[0, 1], y=[95, 95], xaxis='x2', mode='lines', line=dict(color='#991B1B', width=2, dash='dash'), showlegend=False, hoverinfo='skip'))
        fig_b.update_layout(width=960, height=400, title_x=0.5, plot_bgcolor='white', yaxis_range=[60, y_max], xaxis2=dict(overlaying='x', range=[0, 1], visible=False, showgrid=False, fixedrange=True), margin=dict(l=60, r=50, t=50, b=80), font=dict(size=16, family='Agency FB'))
        fig_b.update_yaxes(title_text="% PAH", title_font=dict(size=20, weight='bold'))
        img_b_bytes = safe_render_fig(fig_b)
        pdf.image(BytesIO(img_b_bytes), x=10, y=45, w=190)

    phase_fills = {
        "PRE-PHV": (209, 250, 229),
        "CIRCA-PHV": (254, 243, 199),
        "POST-PHV": (219, 234, 254),
        "DATOS INSUFICIENTES": (241, 245, 249),
    }

    def wrap_pdf_text(text, width):
        lines = []
        current_line = ""
        for word in safe_text(text).split():
            candidate = f"{current_line} {word}".strip()
            if current_line and pdf.get_string_width(candidate) > width:
                lines.append(current_line)
                current_line = word
            else:
                current_line = candidate
        if current_line:
            lines.append(current_line)
        return lines

    def color_from_hex(color):
        return tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))

    # ESTRATEGIA DE ENTRENAMIENTO
    pdf.set_y(128)
    pdf.set_font(font_name, "", 16)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 7, safe_text("Estrategia de Entrenamiento Personalizada"), ln=True, align="C")
    pdf.ln(1)

    if not data_jug.empty:
        guidance = data_processor.build_training_guidance(
            data_jug['M.O'].values[0],
            data_jug['Gr.T'].values[0],
            data_jug['% PHV'].values[0],
        )
        pdf.set_fill_color(*phase_fills[guidance['fase']])
        pdf.set_text_color(*color_from_hex(guidance['fase_hex']))
        pdf.set_font(font_name, "", 11)
        pdf.cell(
            0, 7, safe_text(f"ESTATUS: {guidance['fase']}"),
            border=0, ln=True, fill=True, align="C",
        )
        pdf.ln(1)

        pdf.set_fill_color(*guidance['alerta_rgb_fill'])
        pdf.set_text_color(*guidance['alerta_rgb_txt'])
        pdf.set_font(font_name, "", 10.5)
        pdf.multi_cell(
            0, 4.4,
            safe_text(f"{guidance['alerta_titulo']} - {guidance['alerta_texto']}"),
            border=0, fill=True, align="C",
        )
        pdf.ln(1)

        pdf.set_font(font_name, "", 9.5)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(
            0, 4.4,
            safe_text(f"Perfil de riesgo: {guidance['riesgo_resumen']}"),
            border=0, align="L",
        )

        cards_top = max(pdf.get_y() + 2, 160)
        cards_bottom = 277
        cards_height = cards_bottom - cards_top
        cards = [
            (
                10, 94, "Foco Condicional",
                list(guidance['foco_condicional'].items()),
            ),
            (106, 94, "Foco Técnico-Táctico", guidance['foco_tecnico']),
        ]
        for x, width, title, items in cards:
            pdf.set_fill_color(248, 250, 252)
            pdf.set_draw_color(203, 213, 225)
            pdf.rect(x, cards_top, width, cards_height, style="DF")
            pdf.set_fill_color(239, 246, 255)
            pdf.rect(x, cards_top, width, 11, style="F")
            pdf.set_fill_color(59, 130, 246)
            pdf.rect(x, cards_top, 1.5, 11, style="F")
            pdf.set_font(font_name, "", 12)
            pdf.set_text_color(30, 58, 138)
            pdf.set_xy(x + 4, cards_top + 2)
            pdf.cell(width - 8, 7, safe_text(title), align="C")

            y_text = cards_top + 13
            text_width = width - 8
            for subtitle, description in items:
                pdf.set_font(font_name, "", 10.5)
                pdf.set_text_color(30, 58, 138)
                pdf.set_fill_color(224, 242, 254)
                pdf.set_xy(x + 4, y_text)
                pdf.cell(text_width, 5.2, safe_text(subtitle.upper()), border=0, fill=True)
                y_text = pdf.get_y() + 5.2 + 0.6

                pdf.set_font(font_name, "", 9.5)
                pdf.set_text_color(51, 65, 85)
                line_height = 4.3
                pdf.set_xy(x + 4, y_text)
                pdf.multi_cell(
                    text_width, line_height, safe_text(description),
                    border=0, align="J",
                )
                y_text = pdf.get_y() + 1.0
            if y_text - 1.0 > cards_bottom - 4:
                raise ValueError(f"El contenido de {title} excede el límite inferior de la página 3.")
    else:
        pdf.set_font(font_name, "", 12)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(
            0, 6,
            safe_text("Selecciona un jugador específico para ver la estrategia personalizada."),
            align="C",
        )

    # =========================================================
    # PÁGINA 4: CUIDADO FÍSICO Y PREVENCIÓN
    # =========================================================
    add_page_header("Cuidado Físico y Prevención de Lesiones")
    pdf.set_auto_page_break(False)
    if data_jug.empty:
        pdf.set_font(font_name, "", 13)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(
            0, 7,
            safe_text("Selecciona un jugador específico para ver la estrategia personalizada."),
            align="C",
        )
    else:
        guidance = data_processor.build_training_guidance(
            data_jug['M.O'].values[0],
            data_jug['Gr.T'].values[0],
            data_jug['% PHV'].values[0],
        )

        pdf.set_fill_color(*phase_fills[guidance['fase']])
        pdf.set_text_color(*color_from_hex(guidance['fase_hex']))
        pdf.set_font(font_name, "", 12)
        pdf.rect(10, 42, 190, 10, style="F")
        pdf.set_xy(12, 43)
        pdf.cell(186, 8, safe_text(f"ESTATUS: {guidance['fase']}"), align="C")

        def draw_list_card(title, items, top, height):
            x, width = 10, 190
            pdf.set_fill_color(248, 250, 252)
            pdf.set_draw_color(203, 213, 225)
            pdf.rect(x, top, width, height, style="DF")
            pdf.set_font(font_name, "", 12.5)
            pdf.set_text_color(15, 23, 42)
            pdf.set_xy(x + 5, top + 4)
            pdf.cell(width - 10, 7, safe_text(title))

            pdf.set_font(font_name, "", 10.5)
            pdf.set_text_color(51, 65, 85)
            line_height = 4.6
            text_width = width - 10
            wrapped = [wrap_pdf_text(f"- {item}", text_width) for item in items]
            paragraph_gap = 0.8
            text_height = sum(len(lines) * line_height for lines in wrapped)
            text_height += max(0, len(wrapped) - 1) * paragraph_gap
            content_top = top + 13
            content_bottom = top + height - 4
            available_height = content_bottom - content_top
            if text_height > available_height:
                raise ValueError(f"El contenido de {title} excede el espacio asignado en la página 4.")
            y_text = content_top + (available_height - text_height) / 2
            for lines in wrapped:
                pdf.set_xy(x + 5, y_text)
                pdf.multi_cell(
                    text_width, line_height, safe_text("\n".join(lines)),
                    border=0, align="L",
                )
                y_text = pdf.get_y() + paragraph_gap

        draw_list_card(
            "Zonas más sensibles en esta etapa",
            guidance['prevencion_zonas'],
            top=55,
            height=52,
        )
        draw_list_card(
            "Recomendaciones de carga y seguimiento",
            guidance['prevencion_pautas'],
            top=110,
            height=75,
        )

        pdf.set_font(font_name, "", 13)
        pdf.set_text_color(15, 23, 42)
        pdf.set_xy(10, 188)
        pdf.cell(190, 7, safe_text("Guía rápida ante molestias (Semáforo)"))

        pdf.set_font(font_name, "", 10)
        line_height = 4.4
        bar_x, bar_width, bar_gap = 10, 190, 2
        bar_y = 197
        for item in guidance['semaforo']:
            x_label = bar_x + 6
            pdf.set_font(font_name, "", 12)
            label_w = max(28, pdf.get_string_width(safe_text("AMARILLO")) + 6)
            x_desc = x_label + label_w
            w_desc = bar_x + bar_width - x_desc - 4
            pdf.set_font(font_name, "", 10)
            text_lines = wrap_pdf_text(item['texto'], w_desc)
            bar_height = max(19, 6 + len(text_lines) * line_height + 3)
            pdf.set_fill_color(*item['rgb_fill'])
            pdf.rect(bar_x, bar_y, bar_width, bar_height, style="F")
            pdf.set_fill_color(*item['accent_rgb'])
            pdf.rect(bar_x, bar_y, 4, bar_height, style="F")
            pdf.set_text_color(*item['rgb_txt'])
            pdf.set_xy(x_label, bar_y + 2)
            pdf.cell(label_w, 6, safe_text(item['nombre']))
            pdf.set_font(font_name, "", 10)
            pdf.set_text_color(51, 65, 85)
            pdf.set_xy(x_desc, bar_y + 2)
            pdf.multi_cell(
                w_desc, line_height, safe_text("\n".join(text_lines)),
                border=0, align="L",
            )
            bar_y += bar_height + bar_gap

        if bar_y - bar_gap > 278:
            raise ValueError("El semáforo excede el límite inferior de la página 4.")

    pdf.c_margin = 1.0
    return bytes(pdf.output())