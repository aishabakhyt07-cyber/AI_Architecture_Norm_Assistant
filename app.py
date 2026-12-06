import os, sqlite3, html, uuid
from datetime import datetime
import streamlit as st
from rag import ask, ingest_pdf, list_documents, get_history, save_message, create_chat, delete_chat, rename_chat, get_chat_messages

st.set_page_config(page_title="AI Architecture Norm Assistant", page_icon="🏛️", layout="wide", initial_sidebar_state="expanded")
if "user_db_id" not in st.session_state:
    st.session_state.user_db_id = uuid.uuid4().hex

DB_PATH = f"database_{st.session_state.user_db_id}.sqlite3"
# Index the supplied sample PDF on first launch (keyword mode works without an API key).
if not list_documents(DB_PATH):
    sample_dir = "data"
    if os.path.isdir(sample_dir):
        for filename in os.listdir(sample_dir):
            if filename.lower().endswith(".pdf"):
                with open(os.path.join(sample_dir, filename), "rb") as fh:
                    ingest_pdf(DB_PATH, filename, fh.read())

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#172536; --muted:#718096; --line:#e7ebf0; --paper:#f5f7fa; --accent:#244a68; --accent2:#477b91; }
.stApp { background:var(--paper); color:var(--ink); font-family:'DM Sans',sans-serif; }
[data-testid="stHeader"] { background:rgba(245,247,250,.88); }
.block-container { max-width:1440px; padding-top:2rem; padding-bottom:3rem; }
[data-testid="stSidebar"] { background:#142536; border-right:1px solid #25394c; }
[data-testid="stSidebar"] * { color:#edf3f7 !important; }
[data-testid="stSidebar"] [data-testid="stButton"] button { background:#20384d; border:1px solid #34516a; color:#fff; border-radius:10px; }
.brand { display:flex; gap:13px; align-items:center; padding:8px 0 24px; }
.brand-mark { width:44px;height:44px;border-radius:13px;background:#eaf1f4;color:#244a68;display:grid;place-items:center;font-size:23px; }
.brand-title { font:800 17px Manrope,sans-serif; color:white; line-height:1.2; }
.brand-sub { color:#a9bac8; font-size:11px; margin-top:4px; letter-spacing:.08em; text-transform:uppercase; }
.eyebrow { color:#668095; font-size:11px; font-weight:700; letter-spacing:.14em; text-transform:uppercase; }
.hero { background:linear-gradient(120deg,#19334a,#2c526b); color:white; padding:30px 34px; border-radius:20px; margin:4px 0 24px; box-shadow:0 14px 35px rgba(28,55,76,.12); }
.hero h1 { color:white; font:800 clamp(26px,3vw,38px) Manrope,sans-serif; margin:7px 0 8px; }
.hero p { color:#d0dce4; max-width:720px; margin:0; font-size:14px; }
.hero-kicker { color:#a9c3d2; font-size:11px; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }
.metric { background:white; border:1px solid var(--line); border-radius:15px; padding:17px 18px; min-height:105px; }
.metric-label { color:var(--muted); font-size:12px; }
.metric-value { color:var(--ink); font:800 25px Manrope,sans-serif; margin-top:8px; }
.panel { background:white; border:1px solid var(--line); border-radius:16px; padding:20px; }
.panel-title { font:700 16px Manrope,sans-serif; margin-bottom:8px; color:#20364a; }
.source { background:#f3f7f9; border:1px solid #e0e9ee; border-left:3px solid #477b91; padding:12px 14px; border-radius:9px; margin:8px 0; font-size:13px; }
.stButton>button, .stDownloadButton>button { border-radius:10px; font-weight:600; min-height:42px; }
.stButton>button[kind="primary"] { background:#244a68; border-color:#244a68; }
.stTextInput input, .stTextArea textarea { border-radius:10px; }
[data-testid="stChatMessage"] { background:white; border:1px solid var(--line); border-radius:14px; }
footer { visibility:hidden; }
[data-testid="stSidebar"] [data-testid="stRadio"] {
    background: transparent !important;
    border: none !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {
    background: transparent !important;
    gap: 12px !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: transparent !important;
    color: #edf3f7 !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #edf3f7 !important;
}
</style>
""", unsafe_allow_html=True)

if "language" not in st.session_state: st.session_state.language = "Қазақша"
if "chat_id" not in st.session_state: st.session_state.chat_id = None
if "page" not in st.session_state: st.session_state.page = "Чат"

L = st.session_state.language == "Қазақша"
def tr(kk, ru): return kk if L else ru

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-mark">⌂</div><div><div class="brand-title">AI Architecture<br>Norm Assistant</div><div class="brand-sub">Kazakhstan · Building codes</div></div></div>', unsafe_allow_html=True)
    st.session_state.language = st.selectbox("Тіл / Язык", ["Қазақша", "Русский"], index=0 if st.session_state.language=="Қазақша" else 1)
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    pages = [tr("Чат", "Чат"), tr("Құжаттар", "Документы"), tr("Тарих", "История"), tr("Жоба туралы", "О проекте")]
    selected = st.radio(tr("НАВИГАЦИЯ", "НАВИГАЦИЯ"), pages, label_visibility="visible", index=pages.index(st.session_state.page) if st.session_state.page in pages else 0)
    st.session_state.page = selected
    st.markdown("<div style='height:18px'></div><div style='color:#91a7b8;font-size:11px;letter-spacing:.12em;font-weight:700'>СОҢҒЫ ӘҢГІМЕЛЕР</div>", unsafe_allow_html=True)
    chats = get_history(DB_PATH, limit=8)
    for cid, title, updated in chats:
        if st.button(("• " + title[:26]), key=f"side_{cid}", use_container_width=True):
            st.session_state.chat_id = cid; st.session_state.page = pages[0]; st.rerun()
    if st.button("＋  " + tr("Жаңа чат", "Новый чат"), use_container_width=True):
        st.session_state.chat_id = create_chat(DB_PATH); st.session_state.page = pages[0]; st.rerun()
    st.markdown("<div style='height:22px'></div><div style='color:#91a7b8;font-size:11px'>DEMO BUILD · 0.1.0</div>", unsafe_allow_html=True)

# Resolve page label after language selection
page = st.session_state.page
is_chat = page in ["Чат"]
is_docs = page in ["Құжаттар", "Документы"]
is_history = page in ["Тарих", "История"]

if is_chat:
    docs = list_documents(DB_PATH)
    st.markdown('<div class="hero"><div class="hero-kicker">Research workspace · Kazakhstan</div><h1>AI Architecture<br>Norm Assistant</h1><p>'+tr("Қазақстанның сәулет, қала құрылысы және құрылыс нормалары бойынша интеллектуалды көмекші. Сұрақ қойыңыз — жүйе құжаттардан үзінділерді іздеп, дереккөздерін көрсетеді.", "Интеллектуальный помощник по нормам архитектуры, градостроительства и строительства Казахстана. Задайте вопрос — система найдёт фрагменты документов и покажет источники.")+'</p></div>', unsafe_allow_html=True)
    c1,c2,c3 = st.columns(3)
    with c1: st.markdown(f'<div class="metric"><div class="metric-label">{tr("Индекстелген құжаттар", "Документов в базе")}</div><div class="metric-value">{len(docs)}</div></div>', unsafe_allow_html=True)
    with c2: st.markdown(f'<div class="metric"><div class="metric-label">{tr("Жауап беру тілі", "Язык ответа")}</div><div class="metric-value" style="font-size:21px">KK / RU</div></div>', unsafe_allow_html=True)
    with c3: st.markdown(f'<div class="metric"><div class="metric-label">{tr("Дереккөзге сілтеме", "Ссылки на источники")}</div><div class="metric-value" style="font-size:21px">PDF · page</div></div>', unsafe_allow_html=True)
    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
    if st.session_state.chat_id is None: st.session_state.chat_id = create_chat(DB_PATH)
    chat_id = st.session_state.chat_id
    messages = get_chat_messages(DB_PATH, chat_id)
    for role, content, sources in messages:
        with st.chat_message(role):
            st.markdown(content)
            if role == "assistant" and sources:
                with st.expander(tr("Дереккөздер", "Источники")):
                    for s in sources:
                        st.markdown(f"**{s['source']}** · {tr('бет','стр.')} {s['page']}\n\n{ s['text'][:450] }")
    prompt = st.chat_input(tr("Мысалы: Қоғамдық ғимараттарды жобалауда қандай талаптар бар?", "Например: Какие требования применяются при проектировании общественных зданий?"))
    if prompt:
        save_message(DB_PATH, chat_id, "user", prompt, [])
        with st.chat_message("user"): st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner(tr("Құжаттардан іздеп жатырмын...", "Ищу в документах...")):
                answer, hits = ask(DB_PATH, prompt, language="kk" if L else "ru")
            st.markdown(answer)
            if hits:
                with st.expander(tr("Дереккөздер", "Источники"), expanded=True):
                    for s in hits:
                        st.markdown(f"**{s['source']}** · {tr('бет','стр.')} {s['page']}\n\n{s['text'][:450]}")
        save_message(DB_PATH, chat_id, "assistant", answer, hits)
        st.rerun()

elif is_docs:
    st.markdown(f"<div class='eyebrow'>{tr('БІЛІМ БАЗАСЫ','БАЗА ЗНАНИЙ')}</div><h1 style='font-family:Manrope'>{tr('Құжаттар кітапханасы','Библиотека документов')}</h1>", unsafe_allow_html=True)
    st.write(tr("PDF құжаттарын жүктеп, мәтінін AI іздеу жүйесіне қосыңыз.", "Загрузите PDF-документы и добавьте их текст в поисковую базу AI."))
    uploaded = st.file_uploader(tr("PDF файлдарын таңдаңыз", "Выберите PDF-файлы"), type=["pdf"], accept_multiple_files=True)
    if uploaded and st.button(tr("Құжаттарды өңдеу", "Обработать документы"), type="primary"):
        progress = st.progress(0); status = st.empty()
        for i, f in enumerate(uploaded):
            status.info(f"{tr('Өңделуде','Обработка')}: {f.name}")
            result = ingest_pdf(DB_PATH, f.name, f.getvalue())
            progress.progress((i+1)/len(uploaded))
            st.write(f"{f.name}: {result}")
        st.success(tr("Өңдеу аяқталды.", "Обработка завершена."))
    st.markdown("<div style='height:12px'></div><div class='panel-title'>"+tr("Жүктелген құжаттар", "Загруженные документы")+"</div>", unsafe_allow_html=True)
    for d in list_documents(DB_PATH):
        with st.container(border=True):
            st.markdown(f"**{d['name']}**  \n<small>{d['pages']} {tr('бет','стр.')} · {d['chunks']} {tr('үзінді','фрагментов')} · {d['added']}</small>", unsafe_allow_html=True)
    st.markdown("<div style='height:22px'></div><div class='panel-title'>"+tr("Ресми құжаттар каталогы", "Каталог официальных документов")+"</div>", unsafe_allow_html=True)
    import json
    catalog_path=os.path.join("metadata","documents.json")
    if os.path.exists(catalog_path):
        with open(catalog_path,encoding="utf-8") as fh: catalog=json.load(fh)
        for item in catalog:
            with st.container(border=True):
                st.markdown(f"**{item['code']} — {item['title_kk'] if L else item['title_ru']}**")
                st.caption(item['status'])
                st.markdown(f"[PDF / ресми дереккөз]({item['official_url']})")
    st.info(tr("Ескерту: ескі нормативтік құжаттың болуы оның қазір қолданыста екенін білдірмейді. Әр құжаттың мәртебесін ресми каталогпен тексеріңіз.", "Важно: наличие старого нормативного документа не означает, что он действует сейчас. Проверяйте статус каждого документа по официальному каталогу."))

elif is_history:
    st.markdown(f"<div class='eyebrow'>WORKSPACE</div><h1 style='font-family:Manrope'>{tr('Чат тарихы','История чатов')}</h1>", unsafe_allow_html=True)
    for cid, title, updated in get_history(DB_PATH, limit=100):
        with st.container(border=True):
            a,b,c = st.columns([5,1,1])
            a.markdown(f"**{title}**  \n<small>{updated}</small>", unsafe_allow_html=True)
            if b.button(tr("Ашу","Открыть"), key=f"open_{cid}"):
                st.session_state.chat_id=cid; st.session_state.page="Чат" if L else "Чат"; st.rerun()
            if c.button(tr("Өшіру","Удалить"), key=f"del_{cid}"):
                delete_chat(DB_PATH,cid); st.rerun()

else:
    st.markdown(f"<div class='eyebrow'>ABOUT</div><h1 style='font-family:Manrope'>{tr('Жоба туралы','О проекте')}</h1>", unsafe_allow_html=True)
    st.markdown("""
    <div class='panel'>
    <div class='panel-title'>AI Architecture Norm Assistant</div>
    Бұл — Қазақстандағы сәулет, қала құрылысы және құрылыс саласының нормативтік құжаттарымен жұмыс істеуге арналған оқу-жобалық AI көмекші.
    <br><br><b>Мүмкіндіктері:</b><ul><li>PDF құжаттарын жүктеу және индекстеу</li><li>Қазақша және орысша сұрақтарға жауап беру</li><li>Құжат атауы мен беті бойынша дереккөз көрсету</li><li>Чат тарихын SQLite базасында сақтау</li></ul>
    <b>Шектеуі:</b> жүйе нормативтің заңды күшін өздігінен растамайды. Жобалау шешімдерін қабылдамас бұрын ресми қолданыстағы редакцияны және маманның қорытындысын тексеру қажет.
    </div>
    """, unsafe_allow_html=True) 
