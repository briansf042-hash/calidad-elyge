import streamlit as st
from streamlit_cropper import st_cropper
from fpdf import FPDF
from PIL import Image, ImageDraw
import datetime
import tempfile
import csv
import os

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Gestión Calidad ELYGE", layout="wide", page_icon="🏗️")

if 'uploader_key' not in st.session_state: st.session_state.uploader_key = 0

def resetear_elemento():
    st.session_state.fallas_log = []
    st.session_state.elemento_actual = ""
    st.session_state.uploader_key += 1
    st.toast("Listo para el siguiente.", icon="✅")

# --- FUNCIONES DE CÁLCULO ---
def obtener_dims_ajustadas(img_w, img_h, max_w, max_h):
    ratio_img = img_w / img_h
    ratio_box = max_w / max_h
    if ratio_img > ratio_box:
        w_final = max_w
        h_final = w_final / ratio_img
    else:
        h_final = max_h
        w_final = h_final * ratio_img
    return w_final, h_final

# Función para calcular altura de fila según el texto
def calcular_altura_fila(pdf, texto, ancho_columna, altura_linea=7):
    """Calcula la altura total que ocupará un texto en MultiCell"""
    # Guardamos la fuente actual para cálculos precisos
    pdf.set_font('Arial', '', 9) 
    # FPDF no tiene un método directo simple, así que simulamos:
    # Contamos cuántas veces el texto supera el ancho
    palabras = texto.split(' ')
    lineas = 1
    linea_actual = ""
    for palabra in palabras:
        ancho_palabra = pdf.get_string_width(palabra + " ")
        ancho_linea = pdf.get_string_width(linea_actual)
        if ancho_linea + ancho_palabra > ancho_columna:
            lineas += 1
            linea_actual = palabra + " "
        else:
            linea_actual += palabra + " "
    
    # También contar saltos de línea explícitos
    lineas += texto.count('\n')
    
    return lineas * altura_linea

# --- CLASE PDF ---
class ReporteEjecutivo(FPDF):
    def __init__(self, logo_path=None):
        super().__init__()
        self.logo_path = logo_path

    def header(self):
        # 1. LOGO
        if self.logo_path and os.path.exists(self.logo_path):
            self.image(self.logo_path, x=10, y=10, h=18)
        else:
            self.set_font('Arial', 'B', 16)
            self.set_text_color(0, 0, 0)
            self.set_xy(10, 15)
            self.cell(60, 10, 'ELYGE S.A.C.', 0, 0, 'L')
        
        # 2. TÍTULOS
        self.set_xy(80, 10) 
        self.set_font('Arial', 'B', 12)
        self.set_text_color(0, 0, 0) 
        self.cell(120, 6, 'REPORTE DE NO CONFORMIDAD (RNC)', 0, 1, 'R')
        
        self.set_xy(80, 16)
        self.set_font('Arial', 'B', 9)
        self.set_text_color(60, 60, 60)
        self.cell(120, 5, 'PROYECTO: MULTIFAMILIAR AZUL', 0, 1, 'R')
        
        now = datetime.datetime.now()
        fecha = now.strftime("%d/%m/%Y")
        hora = now.strftime("%I:%M %p") 
        self.set_xy(80, 21)
        self.set_font('Arial', '', 8)
        self.set_text_color(100, 100, 100) 
        self.cell(120, 5, f'FECHA: {fecha}  |  HORA: {hora}', 0, 1, 'R')
        
        # 3. LÍNEA DIVISORIA
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.5)
        self.line(10, 32, 200, 32)
        
        self.set_text_color(0, 0, 0)
        self.ln(25) 

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 7)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Página {self.page_no()} | Sistema de Calidad ELYGE S.A.C.', 0, 0, 'C')

# --- INTERFAZ ---
st.title("🏗️ Supervisión ELYGE - Multifamiliar Azul")

posibles_logos = ["logo.jpeg", "logo.jpg", "logo.png"]
ruta_logo_fijo = None
for ruta in posibles_logos:
    if os.path.exists(ruta):
        ruta_logo_fijo = ruta
        break
ruta_plano_fijo = "plano.jpg"

with st.sidebar:
    st.header("⚙️ Configuración")
    if ruta_logo_fijo: st.image(ruta_logo_fijo, width=100)
    else: logo_file = st.file_uploader("Logo", type=['png','jpg','jpeg'])
    
    st.divider()
    plano_usado = None
    if os.path.exists(ruta_plano_fijo):
        if st.checkbox("Usar Plano Guardado", value=True): plano_usado = Image.open(ruta_plano_fijo)
    if not plano_usado:
        plano_subido = st.file_uploader("Subir Plano", type=['png','jpg','jpeg'])
        if plano_subido: plano_usado = Image.open(plano_subido)

# --- DATOS ---
st.markdown("---")
c1, c2, c3 = st.columns([1, 1, 2])
with c1:
    piso_input = st.selectbox("Nivel", [f"PISO {i:02d}" for i in range(1, 14)] + ["AZOTEA"])
    sector_input = st.selectbox("Sector", [f"S{i}" for i in range(1, 5)])
with c2:
    st.button("🔄 SIGUIENTE ELEMENTO", on_click=resetear_elemento, type="secondary")
with c3:
    if 'elemento_actual' not in st.session_state: st.session_state.elemento_actual = ""
    elemento_input = st.text_input("Elemento", value=st.session_state.elemento_actual, key="input_elemento").upper()

# --- FALLAS ---
st.markdown("### 📝 Registro de Fallas")
if 'fallas_log' not in st.session_state: st.session_state.fallas_log = []

c_form, c_list = st.columns([1, 1])
with c_form:
    with st.container(border=True):
        tipo = st.selectbox("Tipo", ["RECUBRIMIENTO", "TRASLAPE", "LIMPIEZA", "ESTRIBOS", "ANCLAJES", "GEOMETRÍA"], key="sel_tipo")
        det = st.text_area("Detalle", height=70, key="txt_detalle")
        fotos_evidencia = st.file_uploader("Fotos", accept_multiple_files=True, type=['jpg','png'], key=f"f_{len(st.session_state.fallas_log)}_{st.session_state.uploader_key}")
        if st.button("➕ Guardar Falla"):
            if det:
                imgs = []
                if fotos_evidencia:
                    for f in fotos_evidencia:
                        try:
                            img = Image.open(f)
                            if img.mode != 'RGB': img = img.convert('RGB')
                            imgs.append(img)
                        except:
                            st.error(f"Error con imagen {f.name}")
                
                st.session_state.fallas_log.append({"tipo": tipo, "detalle": det, "fotos": imgs})
                st.success("Guardado")

with c_list:
    if st.session_state.fallas_log:
        for i, f in enumerate(st.session_state.fallas_log):
            st.caption(f"{i+1}. {f['tipo']} ({len(f['fotos'])} fotos) - {f['detalle'][:40]}...")

# --- GENERACIÓN ---
if plano_usado:
    st.markdown("---")
    st.markdown("### 📍 Ubicación")
    rect = st_cropper(plano_usado, realtime_update=True, box_color='red', aspect_ratio=None, return_type='box', key=f"crop_{st.session_state.uploader_key}")

    if st.button("💾 GENERAR REPORTE OFICIAL", type="primary"):
        if not elemento_input or not st.session_state.fallas_log:
            st.error("Faltan datos.")
        else:
            try:
                logo_final = ruta_logo_fijo if ruta_logo_fijo else (logo_file if 'logo_file' in locals() and logo_file else None)
                pdf = ReporteEjecutivo(logo_path=logo_final)
                pdf.add_page()
                
                # 1. DATOS
                pdf.set_y(35)
                pdf.set_fill_color(240, 240, 240)
                pdf.set_font('Arial', 'B', 10)
                pdf.cell(0, 8, f"UBICACIÓN: {piso_input} - {sector_input} | ELEMENTO: {elemento_input}", 0, 1, 'C', True)
                pdf.ln(3)

                # 2. CROQUIS
                pdf.set_font('Arial', 'B', 9)
                pdf.set_text_color(0, 51, 102)
                pdf.cell(0, 6, "1. CROQUIS DE UBICACIÓN", 0, 1, 'L')
                pdf.set_text_color(0, 0, 0)
                
                img_full = plano_usado.copy()
                if img_full.mode != 'RGB': img_full = img_full.convert('RGB')
                
                draw = ImageDraw.Draw(img_full)
                l, t, w, h = rect['left'], rect['top'], rect['width'], rect['height']
                grosor = int(max(img_full.width, img_full.height) / 150)
                draw.rectangle([l, t, l+w, t+h], outline="red", width=grosor if grosor > 3 else 3)
                
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f_plano:
                    img_full.save(f_plano.name)
                    w_pdf, h_pdf = obtener_dims_ajustadas(img_full.width, img_full.height, 190, 90)
                    x_center = (210 - w_pdf) / 2
                    pdf.image(f_plano.name, x=x_center, y=pdf.get_y(), w=w_pdf, h=h_pdf)
                    pdf.ln(h_pdf + 4)

                # 3. TABLA (CORREGIDA - ALTURA DINÁMICA)
                if pdf.get_y() > 240: pdf.add_page()

                pdf.set_font('Arial', 'B', 9)
                pdf.set_text_color(0, 51, 102)
                pdf.cell(0, 6, "2. RESUMEN DE OBSERVACIONES", 0, 1, 'L')
                
                pdf.set_fill_color(0, 51, 102) 
                pdf.set_text_color(255, 255, 255)
                pdf.cell(10, 7, "#", 1, 0, 'C', True)
                pdf.cell(45, 7, "TIPO", 1, 0, 'C', True)
                pdf.cell(135, 7, "DESCRIPCIÓN", 1, 1, 'C', True)
                pdf.set_text_color(0, 0, 0)
                pdf.ln(7)

                pdf.set_font('Arial', '', 9)
                fill = False 
                
                for i, f in enumerate(st.session_state.fallas_log):
                    
                    # 1. CALCULAR ALTURA NECESARIA
                    # El ancho de la columna descripción es 135mm
                    altura_necesaria = calcular_altura_fila(pdf, f['detalle'], 135, 7)
                    
                    # 2. CHECK SALTO DE PÁGINA CON ALTURA REAL
                    if pdf.get_y() + altura_necesaria > 270:
                        pdf.add_page()
                        fill = False # Reiniciar zebra en nueva hoja
                    
                    # 3. DIBUJAR FILA
                    if fill: pdf.set_fill_color(245, 245, 245)
                    else: pdf.set_fill_color(255, 255, 255)
                    
                    x_start = pdf.get_x()
                    y_start = pdf.get_y()
                    
                    # Celdas Izquierda (Altura Dinámica)
                    # Usamos la altura calculada para que el fondo gris cubra todo
                    pdf.cell(10, altura_necesaria, str(i+1), 0, 0, 'C', True)
                    pdf.cell(45, altura_necesaria, f['tipo'], 0, 0, 'C', True)
                    
                    # Celda Derecha (MultiCell)
                    # El MultiCell dibuja y baja el cursor
                    x_desc = pdf.get_x()
                    pdf.multi_cell(135, 7, f['detalle'], 0, 'L', True)
                    
                    # 4. DIBUJAR BORDES FINALES (ENCIMA)
                    # Volvemos arriba para dibujar los marcos negros de toda la altura
                    pdf.set_xy(x_start, y_start)
                    pdf.set_draw_color(220, 220, 220)
                    pdf.rect(x_start, y_start, 10, altura_necesaria)
                    pdf.rect(x_start+10, y_start, 45, altura_necesaria)
                    pdf.rect(x_start+55, y_start, 135, altura_necesaria)
                    
                    # Mover cursor para siguiente fila
                    pdf.set_xy(10, y_start + altura_necesaria)
                    
                    fill = not fill

                pdf.ln(5)

                # 4. FOTOS
                if pdf.get_y() > 220: pdf.add_page()
                
                pdf.set_font('Arial', 'B', 9)
                pdf.set_text_color(0, 51, 102)
                pdf.cell(0, 8, "3. EVIDENCIA FOTOGRÁFICA", 0, 1, 'L')
                pdf.ln(2)

                x_left, x_right = 12, 108 
                box_w, box_h = 92, 95 
                y_cursor = pdf.get_y()
                col = 0
                
                for i_obs, f in enumerate(st.session_state.fallas_log):
                    for i_foto, img in enumerate(f['fotos']):
                        
                        if col == 0 and (y_cursor + box_h > 280):
                            pdf.add_page()
                            y_cursor = pdf.get_y() + 5

                        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f_img:
                            img.save(f_img.name)
                            curr_x = x_left if col == 0 else x_right
                            
                            pdf.set_fill_color(252, 252, 252)
                            pdf.set_draw_color(200, 200, 200)
                            pdf.rect(curr_x, y_cursor, box_w, box_h, 'DF')
                            
                            max_iw = box_w - 2
                            max_ih = box_h - 10 
                            wf, hf = obtener_dims_ajustadas(img.width, img.height, max_iw, max_ih)
                            
                            off_x = (box_w - wf) / 2
                            off_y = (max_ih - hf) / 2
                            pdf.image(f_img.name, x=curr_x + off_x, y=y_cursor + 1 + off_y, w=wf, h=hf)
                            
                            pdf.set_xy(curr_x, y_cursor + box_h - 8)
                            pdf.set_font('Arial', 'B', 8)
                            pdf.set_text_color(0, 0, 0)
                            txt = f"Obs {i_obs+1}.{i_foto+1}: {f['tipo']}"
                            pdf.cell(box_w, 5, txt, 0, 0, 'C')
                            
                            if col == 1:
                                col = 0
                                y_cursor += box_h + 3
                            else:
                                col = 1

                cant = len(st.session_state.fallas_log)
                name = f"RNC_{piso_input}_{elemento_input}_{cant}OBS.pdf".replace(" ", "")
                pdf_bytes = pdf.output(dest='S').encode('latin-1')
                st.download_button("📥 DESCARGAR REPORTE OFICIAL", pdf_bytes, file_name=name, mime="application/pdf")

            except Exception as e:
                st.error(f"Error: {e}")