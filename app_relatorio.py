import streamlit as st
from fpdf import FPDF
import pandas as pd
import io
import os 
from PIL import Image 

# --- Constantes ---
APP_TITLE = "📄 Gerador de Relatórios Pedagógicos"
COVER_IMAGE_PATH = "cover.jpg"
DEFAULT_DATA_EMISSAO_STR = pd.to_datetime('today').strftime("%d/%m/%Y") 

# Constantes para PDF
PDF_TITLE = "PORTFÓLIO BIMESTRAL DE MONITORES PEDAGÓGICOS"
PDF_DATA_SECTION_TITLE = "1. DADOS GERAIS DO MONITORAMENTO"
PDF_ACTIVITY_SECTION_TITLE = "REGISTROS FOTOGRÁFICOS DE OFICINAS:"
PDF_GRAY_COLOR_RGB = (89, 89, 89)
PDF_MAX_IMG_WIDTH = 170
PDF_FOOTER_LOCATION = "Raposa" 

# --- Funções Auxiliares para Geração do PDF ---

def _add_cover_page(pdf: FPDF):
    pdf.add_page()
    if os.path.exists(COVER_IMAGE_PATH):
        pdf.image(COVER_IMAGE_PATH, x=0, y=0, w=210, h=297)
    else:
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, f"Erro: Imagem da capa ({COVER_IMAGE_PATH}) nao encontrada!", ln=1, align="C")

def _add_data_page(pdf: FPDF, general_data: dict):
    pdf.add_page()
    pdf.set_font("Arial", "B", size=14)
    pdf.cell(0, 10, txt=PDF_TITLE, ln=1, align="C")
    pdf.ln(15)
    pdf.set_font("Arial", size=11)
    start_x = pdf.l_margin
    start_y = pdf.get_y()
    data_to_display = [
        ("Monitor(a) Pedagógico:", general_data.get('monitor', 'N/A')),
        ("Acompanhamento Pedagógico:", general_data.get('disciplina', 'N/A')),
        ("Escola:", general_data.get('escola', 'N/A')),
        ("Gestor:", general_data.get('gestor', 'N/A')),
        ("Coordenador:", general_data.get('coordenador', 'N/A')),
        ("Data:", general_data.get('data_emissao', 'N/A')),
        ("Turma:", general_data.get('turma', 'N/A'))
    ]
    line_height = 8
    label_width = 65
    text_x = start_x + 5
    current_y = start_y + 5
    for label, value in data_to_display:
        pdf.set_xy(text_x, current_y)
        pdf.set_font("Arial", "B", size=11)
        pdf.cell(label_width, line_height, label, 0, 0)
        pdf.set_font("Arial", "", size=11)
        pdf.cell(0, line_height, value, 0, 1)
        current_y += line_height
    rect_height = (len(data_to_display) * line_height) + 10
    rect_width = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.rect(start_x, start_y, rect_width, rect_height)
    pdf.set_y(start_y + rect_height + 10)

def _add_activity_page(pdf: FPDF, activity_data: dict, index: int, emission_date: str, monitor_name: str):
    pdf.add_page()
    pdf.set_font("Arial", "B", size=12)
    pdf.set_y(pdf.t_margin + 10)
    pdf.cell(0, 8, f"{index + 1}. {PDF_ACTIVITY_SECTION_TITLE}", ln=1, align="L")
    pdf.ln(10)
    current_y_for_details = pdf.get_y()
    pdf.set_text_color(*PDF_GRAY_COLOR_RGB)
    pdf.set_font("Arial", "I", size=10)
    theme_text = f"Tema da aula: {activity_data.get('tema', 'N/A')}"
    theme_width = pdf.get_string_width(theme_text)
    theme_x = (pdf.w - theme_width) / 2
    pdf.set_xy(theme_x, current_y_for_details)
    pdf.cell(theme_width, 6, theme_text, 0, 1, 'L')
    date_text = f"Data: {activity_data.get('data', 'N/A')}"
    date_width = pdf.get_string_width(date_text)
    date_x = (pdf.w - date_width) / 2
    pdf.set_xy(date_x, current_y_for_details + 6)
    pdf.cell(date_width, 6, date_text, 0, 1, 'L')
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Arial", "", size=10)
    pdf.ln(10)
    y_after_image = pdf.get_y() + 100 
    if activity_data.get('imagem_data'):
        try:
            image_stream = io.BytesIO(activity_data['imagem_data'])
            img = Image.open(image_stream)
            original_img_width_px, original_img_height_px = img.size
            dpi = 96
            original_img_width = original_img_width_px * 25.4 / dpi
            original_img_height = original_img_height_px * 25.4 / dpi
            if original_img_height == 0: raise ValueError("Altura da imagem inválida")
            ratio = original_img_width / original_img_height
            img_w_final = PDF_MAX_IMG_WIDTH
            img_h_final = img_w_final / ratio
            available_height = (pdf.h - pdf.b_margin - 30) - pdf.get_y()
            if img_h_final > available_height:
                img_h_final = available_height
                img_w_final = img_h_final * ratio
            image_x = (pdf.w - img_w_final) / 2
            y_before_image = pdf.get_y()
            image_stream.seek(0)
            pdf.image(image_stream, x=image_x, y=y_before_image, w=img_w_final, h=img_h_final)
            y_after_image = y_before_image + img_h_final + 5
            pdf.set_y(y_after_image)
        except Exception as e:
            st.warning(f"Erro ao processar imagem da atividade {index + 1}: {e}")
            pdf.set_text_color(255, 0, 0)
            pdf.cell(0, 6, f"   [ERRO ao processar/inserir imagem]", ln=1)
            pdf.set_text_color(0, 0, 0)
            pdf.set_y(y_after_image)
    else:
        pdf.set_y(y_after_image)
    pdf.set_y(pdf.h - pdf.b_margin - 15)
    pdf.set_font("Arial", size=10)
    pdf.cell(0, 6, monitor_name, 0, 1, 'C')
    pdf.cell(0, 6, f"{PDF_FOOTER_LOCATION}, dia {emission_date}.", 0, 1, 'C')

def generate_pdf(general_data: dict, activities: list):
    pdf = FPDF()
    _add_cover_page(pdf)
    _add_data_page(pdf, general_data)
    monitor = general_data.get('monitor', 'N/A')
    date_emission = general_data.get('data_emissao', 'N/A')
    for i, activity in enumerate(activities):
        _add_activity_page(pdf, activity, i, date_emission, monitor)
    return pdf.output(dest='S')

# --- Funções Auxiliares do Streamlit ---

def initialize_session_state():
    if 'step' not in st.session_state: st.session_state.step = 1 # Volta a iniciar na Etapa 1 por enquanto
    if 'dados_gerais' not in st.session_state: st.session_state.dados_gerais = {}
    if 'atividades' not in st.session_state: st.session_state.atividades = []
    if 'data_emissao' not in st.session_state.dados_gerais:
        st.session_state.dados_gerais['data_emissao'] = DEFAULT_DATA_EMISSAO_STR

def display_general_data_form():
    is_complete = True
    with st.container(border=True):
        st.session_state.dados_gerais['monitor'] = st.text_input("Monitor(a) Pedagógico:", placeholder="Insira seu nome completo", value=st.session_state.dados_gerais.get('monitor', ''))
        if not st.session_state.dados_gerais['monitor']: is_complete = False
        col1, col2, col3 = st.columns(3)
        st.session_state.dados_gerais['disciplina'] = col1.text_input("Acompanhamento (Disciplina):", placeholder="Ex: Português", value=st.session_state.dados_gerais.get('disciplina', ''))
        if not st.session_state.dados_gerais['disciplina']: is_complete = False
        st.session_state.dados_gerais['escola'] = col2.text_input("Escola:", placeholder="Nome da Escola", value=st.session_state.dados_gerais.get('escola', ''))
        if not st.session_state.dados_gerais['escola']: is_complete = False
        st.session_state.dados_gerais['turma'] = col3.text_input("Turma:", placeholder="Ex: 4º ano", value=st.session_state.dados_gerais.get('turma', ''))
        if not st.session_state.dados_gerais['turma']: is_complete = False
        col4, col5 = st.columns(2)
        st.session_state.dados_gerais['gestor'] = col4.text_input("Gestor:", placeholder="Nome do(a) gestor(a)", value=st.session_state.dados_gerais.get('gestor', ''))
        if not st.session_state.dados_gerais['gestor']: is_complete = False
        st.session_state.dados_gerais['coordenador'] = col5.text_input("Coordenador:", placeholder="Nome do(a) coordenador(a)", value=st.session_state.dados_gerais.get('coordenador', ''))
        if not st.session_state.dados_gerais['coordenador']: is_complete = False
        try: default_date = pd.to_datetime(st.session_state.dados_gerais.get('data_emissao', DEFAULT_DATA_EMISSAO_STR), format="%d/%m/%Y").date()
        except ValueError: default_date = pd.to_datetime('today').date()
        selected_date = st.date_input("Data de Emissão do Relatório:", value=default_date, format="DD/MM/YYYY")
        st.session_state.dados_gerais['data_emissao'] = selected_date.strftime("%d/%m/%Y")
        if not st.session_state.dados_gerais['data_emissao']: is_complete = False
    return is_complete

def display_activities_form():
    all_activities_complete = True
    if not st.session_state.atividades: return False
    for i, activity in enumerate(st.session_state.atividades):
        activity_complete = True
        with st.expander(f"Atividade {i+1}: {activity.get('tema', 'Clique para editar')} - Data: {activity.get('data', 'N/A')}"):
            col1, col2 = st.columns(2)
            activity['tema'] = col1.text_input(f"Tema da aula (Atividade {i+1}):", placeholder="Qual foi o tema principal?", value=activity.get('tema', ''), key=f"tema_{i}")
            if not activity['tema']: activity_complete = False
            try: default_activity_date = pd.to_datetime(activity.get('data', DEFAULT_DATA_EMISSAO_STR), format="%d/%m/%Y").date()
            except ValueError: default_activity_date = pd.to_datetime('today').date()
            selected_activity_date = col2.date_input(f"Data da Atividade {i+1}:", value=default_activity_date, format="DD/MM/YYYY", key=f"data_{i}")
            activity['data'] = selected_activity_date.strftime("%d/%m/%Y")
            if not activity['data']: activity_complete = False

            # --- CAMPO OCULTADO ---
            # activity['descricao'] = st.text_area(f"Descrição/Detalhamento da Atividade {i+1} (Opcional):", placeholder="Descreva brevemente a atividade realizada.", value=activity.get('descricao', ''), key=f"descricao_{i}")
            # ---------------------
            
            uploaded_file = st.file_uploader(f"**REGISTRO FOTOGRÁFICO** da Atividade {i+1} (Obrigatório):", type=["png", "jpg", "jpeg"], key=f"upload_{i}")
            if uploaded_file is not None: activity['imagem_data'] = uploaded_file.getvalue()
            elif 'imagem_data' not in activity or activity.get('imagem_data') is None: activity['imagem_data'] = None
            if activity.get('imagem_data') is None: activity_complete = False 
            if st.button(f"🗑️ Remover Atividade {i+1}", key=f"remover_{i}"):
                st.session_state.atividades.pop(i)
                st.rerun() 
        if not activity_complete: all_activities_complete = False 
    return all_activities_complete

# --- Lógica Principal do Aplicativo Streamlit ---

st.set_page_config(layout="wide")
st.title(APP_TITLE)
st.markdown("---")

initialize_session_state()

# --- Etapa 1: Preenchimento ---
if st.session_state.step == 1:
    st.header("📝 1/3 - Preenchimento dos Dados do Relatório")
    st.subheader("Dados Gerais do Monitoramento")
    general_data_complete = display_general_data_form()
    st.subheader("Registros das Oficinas/Atividades")
    activities_complete = display_activities_form()
    col_add, col_rev = st.columns([1, 4])
    if col_add.button("➕ Adicionar Nova Atividade"):
        st.session_state.atividades.append({'tema': '', 'data': DEFAULT_DATA_EMISSAO_STR, 'descricao': '', 'imagem_data': None })
        st.rerun()
    can_review = general_data_complete and bool(st.session_state.atividades) and activities_complete
    review_button_clicked = col_rev.button("Revisar e Gerar PDF →", type="primary", disabled=not can_review)
    if review_button_clicked and can_review:
        st.session_state.step = 2
        st.rerun()
    elif review_button_clicked and not general_data_complete: st.error("⚠️ Por favor, preencha todos os campos dos Dados Gerais.")
    elif review_button_clicked and not bool(st.session_state.atividades): st.warning("⚠️ Adicione pelo menos uma atividade para revisar.")
    elif review_button_clicked and not activities_complete: st.warning("⚠️ Verifique se todas as atividades adicionadas têm Tema, Data e Imagem preenchidos.")
    elif not bool(st.session_state.atividades) and not review_button_clicked: st.info("Adicione pelo menos uma atividade para revisar.")

# --- Etapa 2: Revisão ---
elif st.session_state.step == 2:
    st.header("🔍 2/3 - Revisão do Relatório")
    st.info("Revise as informações. Para editar, clique em 'Voltar para Edição'.")
    st.subheader("Dados Gerais")
    df_gerais = pd.DataFrame(st.session_state.dados_gerais.items(), columns=['Campo', 'Valor'])
    st.table(df_gerais.rename(columns={'Campo': 'Item', 'Valor': 'Conteúdo'}))
    st.subheader("Atividades Registradas e Registros Fotográficos")
    for i, activity in enumerate(st.session_state.atividades):
        st.markdown(f"**{i+1}. Tema da aula:** {activity.get('tema', 'N/A')} (Data: {activity.get('data', 'N/A')})")
        if activity.get('imagem_data'): st.image(io.BytesIO(activity['imagem_data']), caption=f"Registro Fotográfico da Atividade {i+1}", width=300)
        else: st.error("Imagem não anexada.")
        st.markdown("---")
    col_edit, col_finish = st.columns(2)
    if col_edit.button("← Voltar para Edição", type="secondary"):
        st.session_state.step = 1
        st.rerun()
    if st.session_state.atividades:
        if col_finish.button("✅ Finalizar e Gerar PDF", type="primary"):
            st.session_state.step = 3
            st.rerun()
    else: col_finish.warning("Não é possível gerar o PDF sem atividades.")

# --- Etapa 3: Geração do PDF ---
elif st.session_state.step == 3:
    st.header("🎉 3/3 - Relatório Finalizado")
    st.balloons()
    st.success("O relatório foi preenchido com sucesso! Você pode fazer o download do PDF abaixo.")
    try:
        pdf_bytes_array = generate_pdf(st.session_state.dados_gerais, st.session_state.atividades)
        pdf_bytes = bytes(pdf_bytes_array)
        st.download_button(label="⬇️ Baixar Relatório em PDF", data=pdf_bytes, file_name=f"Relatorio_{st.session_state.dados_gerais.get('monitor', 'Monitor')}_{st.session_state.dados_gerais.get('data_emissao', 'Data').replace('/', '-')}.pdf", mime="application/pdf")
    except Exception as e:
        st.error(f"Ocorreu um erro ao gerar o PDF: {e}")
        st.exception(e)
    st.markdown("---")
    if st.button("Novo Relatório"):
        st.session_state.step = 1 # Volta para o formulário, não para a Home
        st.session_state.dados_gerais = {}
        st.session_state.atividades = []
        st.rerun()