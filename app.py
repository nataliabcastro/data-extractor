"""Streamlit web interface: streamlit run app.py"""
from base64 import b64encode
from html import escape
from pathlib import Path

import streamlit as st

from extractor import extract
from schemas import Extraction

st.set_page_config(page_title="Data Extractor", page_icon="📄", layout="wide")

# --- Color palettes (from the design mockup) -------------------------------
THEMES = {
    "dark": {
        "bg": "#0E1014", "surface": "#161920", "field": "#1C2029", "line": "#2A2F3A",
        "ink": "#E8EAF0", "muted": "#A0A7B6", "accent": "#8EA2FF", "on_accent": "#0E1014",
    },
    "light": {
        "bg": "#F6F7F9", "surface": "#FFFFFF", "field": "#FBFBFC", "line": "#E0E3E9",
        "ink": "#16181D", "muted": "#4B5263", "accent": "#3B5BDB", "on_accent": "#FFFFFF",
    },
}
CATEGORIES = {
    "dark": {
        "people": {"dot": "#FCD34D", "bg": "#3A3013", "fg": "#FDE68A"},
        "dates": {"dot": "#93C5FD", "bg": "#16283F", "fg": "#BFDBFE"},
        "tasks": {"dot": "#F9A8D4", "bg": "#3A1A2E", "fg": "#FBCFE8"},
        "decisions": {"dot": "#86EFAC", "bg": "#12291B", "fg": "#BBF7D0", "line": "#1F4A30"},
    },
    "light": {
        "people": {"dot": "#9CA3AF", "bg": "#E5E7EB", "fg": "#374151"},
        "dates": {"dot": "#3B82F6", "bg": "#BFDBFE", "fg": "#1E3A8A"},
        "tasks": {"dot": "#EC4899", "bg": "#FBCFE8", "fg": "#831843"},
        "decisions": {"dot": "#22C55E", "bg": "#DCFCE7", "fg": "#14532D", "line": "#BBF7D0"},
    },
}
EXAMPLE_FILE = Path(__file__).parent / "examples" / "meeting_notes1.txt"

# --- Session state ----------------------------------------------------------
st.session_state.setdefault("dark", True)
st.session_state.setdefault("source_text", "")
st.session_state.setdefault("result", None)

mode = "dark" if st.session_state.dark else "light"
t = THEMES[mode]
c = CATEGORIES[mode]


def load_example() -> None:
    st.session_state.source_text = EXAMPLE_FILE.read_text(encoding="utf-8")


def toggle_theme() -> None:
    st.session_state.dark = not st.session_state.dark


def load_uploaded_file() -> None:
    uploaded = st.session_state.uploaded_file
    if uploaded is not None:
        st.session_state.source_text = uploaded.getvalue().decode("utf-8")


# --- Styles -----------------------------------------------------------------
st.html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp label, .stApp textarea, .stApp button p, .dx-header, .dx-grid, .dx-card {{ font-family: Inter, system-ui, sans-serif; }}
.stApp {{ background: {t['bg']}; color: {t['ink']}; }}
header[data-testid="stHeader"] {{ display: none; }}
.block-container {{ padding: 0 32px 28px; max-width: 1360px; }}
.stApp p, .stApp label {{ color: {t['ink']}; }}

/* header bar */
.dx-header {{ display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 14px 0; }}
.dx-divider {{ border-bottom: 1px solid {t['line']}; margin: 0 0 12px; }}
.dx-logo {{ display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 16px; }}
.dx-logo-box {{ width: 32px; height: 32px; border-radius: 8px; background: {t['accent']};
  display: flex; align-items: center; justify-content: center; }}
.dx-legend {{ display: flex; gap: 14px; font-size: 13px; flex-wrap: wrap; }}
.dx-legend span {{ display: flex; align-items: center; gap: 6px; color: {t['muted']}; }}
.dx-dot {{ width: 10px; height: 10px; border-radius: 3px; display: inline-block; }}

/* bordered containers become cards */
.st-key-input_card {{ background: {t['surface']}; border: 1px solid {t['line']} !important;
  border-radius: 14px !important; padding: 24px !important; }}
.dx-title {{ margin: 0 0 4px; font-size: 22px; font-weight: 700; color: {t['ink']}; }}
.dx-subtitle {{ margin: 0; font-size: 14px; color: {t['muted']}; }}
.dx-h2 {{ margin: 0; font-size: 16px; font-weight: 600; color: {t['ink']}; }}

/* text area */
.stTextArea textarea {{ background: {t['field']}; color: {t['ink']}; border-radius: 10px;
  font-size: 15px; line-height: 1.55; padding: 16px; }}
.stTextArea [data-baseweb="textarea"], .stTextArea [data-baseweb="base-input"] {{ border-color: {t['line']} !important;
  border-radius: 10px; background: {t['field']}; }}

[data-testid="stTextAreaRootElement"], [data-testid="stTextAreaRootElement"] > div {{
  border-color: {t['line']} !important; border-radius: 10px; }}
.stTextArea textarea::placeholder {{ color: {t['muted']}; opacity: .7; }}
.stDownloadButton button:disabled {{ border-color: {t['line']} !important; opacity: .55; }}

/* buttons */
.stButton button, .stDownloadButton button, [data-testid="stPopover"] button {{ background: {t['field']}; color: {t['ink']};
  border: 1px solid {t['line']}; border-radius: 8px; font-size: 13px; }}
.stButton button[kind="primary"] {{ background: {t['accent']}; color: {t['on_accent']}; border: 0;
  border-radius: 10px; font-weight: 600; font-size: 15px; height: 44px; }}
.stButton button[kind="primary"] p {{ color: {t['on_accent']}; }}

.st-key-theme_btn button {{ border-radius: 999px; height: 38px; padding: 0 14px; }}
.stButton button p, .stDownloadButton button p, [data-testid="stPopover"] button p {{ color: {t['ink']}; }}
/* file uploader */
[data-testid="stFileUploaderDropzone"] {{ background: {t['field']}; border: 1px dashed {t['line']}; border-radius: 8px; }}
[data-testid="stFileUploaderDropzone"] * {{ color: {t['muted']}; }}

/* result cards */
.dx-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
.dx-card {{ background: {t['surface']}; border: 1px solid {t['line']}; border-radius: 12px; padding: 16px; }}
.dx-wide {{ grid-column: span 2; }}
.dx-card-title {{ display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 600;
  color: {t['muted']}; text-transform: uppercase; letter-spacing: .04em; margin-bottom: 10px; }}
.dx-chips {{ display: flex; flex-wrap: wrap; gap: 6px; font-size: 13px; font-weight: 500; }}
.dx-pill {{ padding: 4px 10px; border-radius: 999px; }}
.dx-tag {{ font-weight: 600; font-size: 13px; padding: 2px 8px; border-radius: 6px; }}
.dx-row {{ display: flex; align-items: center; gap: 8px; font-size: 14px; color: {t['ink']}; }}
.dx-list {{ display: flex; flex-direction: column; gap: 8px; }}
.dx-task {{ display: flex; gap: 10px; align-items: center; font-size: 14px; color: {t['ink']}; }}
.dx-task-meta {{ margin-left: auto; display: flex; gap: 6px; font-size: 12px; font-weight: 500; }}
.dx-empty {{ font-size: 14px; color: {t['muted']}; }}
</style>
""")

# --- Header -----------------------------------------------------------------
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" '
    f'stroke="{t["on_accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7l5 5v11a2 2 0 0 1-2 2z"/>'
    '<path d="M9 13h6M9 17h4"/></svg>'
)
LOGO_IMG = f'<img alt="" width="18" height="18" src="data:image/svg+xml;base64,{b64encode(LOGO_SVG.encode()).decode()}">'
legend = "".join(
    f'<span><i class="dx-dot" style="background:{c[key]["dot"]}"></i>{label}</span>'
    for key, label in [("people", "Pessoa"), ("dates", "Data"), ("tasks", "Tarefa"), ("decisions", "Decisão")]
)
header_left, header_right = st.columns([5, 1], vertical_alignment="center")
with header_left:
    st.html(
        f'<div class="dx-header"><div class="dx-logo"><div class="dx-logo-box">{LOGO_IMG}</div>'
        f'Data Extractor</div><div class="dx-legend">{legend}</div></div>'
    )
with header_right:
    st.button(
        "Modo claro" if st.session_state.dark else "Modo escuro",
        icon=":material/light_mode:" if st.session_state.dark else ":material/dark_mode:",
        key="theme_btn",
        on_click=toggle_theme,
        use_container_width=True,
    )
st.html('<div class="dx-divider"></div>')


# --- Result rendering ---------------------------------------------------------
def pill(text: str, colors: dict) -> str:
    return f'<span class="dx-pill" style="background:{colors["bg"]};color:{colors["fg"]}">{escape(text)}</span>'


def tag(text: str, colors: dict) -> str:
    return f'<span class="dx-tag" style="background:{colors["bg"]};color:{colors["fg"]}">{escape(text)}</span>'


def card_title(label: str, dot: str, color: str | None = None) -> str:
    style = f' style="color:{color}"' if color else ""
    return f'<div class="dx-card-title"{style}><i class="dx-dot" style="background:{dot}"></i>{label}</div>'


def render_result(result: Extraction) -> str:
    empty = '<div class="dx-empty">Nada encontrado.</div>'

    people = "".join(pill(p.name, c["people"]) for p in result.people) or empty
    dates = "".join(
        f'<div class="dx-row">{tag(d.date.strftime("%d/%m"), c["dates"])}{escape(d.description)}</div>'
        for d in result.dates
    ) or empty

    task_rows = []
    for task in result.tasks:
        meta = ""
        if task.owner:
            meta += pill(task.owner, c["people"])
        if task.due_date:
            meta += tag(task.due_date.strftime("%d/%m"), c["dates"])
        task_rows.append(
            f'<label class="dx-task"><input type="checkbox" style="accent-color:{c["tasks"]["dot"]}"> '
            f'{escape(task.description)}<span class="dx-task-meta">{meta}</span></label>'
        )
    tasks = "".join(task_rows) or empty

    x = c["decisions"]
    decisions = "".join(
        f'<div style="font-size:14px;line-height:1.6;color:{x["fg"]}">{escape(d)}</div>' for d in result.decisions
    ) or f'<div class="dx-empty" style="color:{x["fg"]}">Nenhuma decisão registrada.</div>'

    return (
        '<div class="dx-grid">'
        f'<div class="dx-card">{card_title("Pessoas", c["people"]["dot"])}<div class="dx-chips">{people}</div></div>'
        f'<div class="dx-card">{card_title("Datas", c["dates"]["dot"])}<div class="dx-list">{dates}</div></div>'
        f'<div class="dx-card dx-wide">{card_title("Tarefas", c["tasks"]["dot"])}<div class="dx-list">{tasks}</div></div>'
        f'<div class="dx-card dx-wide" style="background:{x["bg"]};border-color:{x["line"]}">'
        f'{card_title("Decisões", x["dot"], x["fg"])}{decisions}</div>'
        '</div>'
    )


# --- Main layout ------------------------------------------------------------
left, right = st.columns(2, gap="large")

with left:
    with st.container(border=True, key="input_card"):
        st.html(
            '<h1 class="dx-title">Cole seu texto</h1>'
            '<p class="dx-subtitle">Um e-mail ou anotações de reunião. '
            "Extraímos pessoas, datas, tarefas e decisões.</p>"
        )
        st.text_area(
            "Texto de entrada",
            key="source_text",
            height=340,
            label_visibility="collapsed",
            placeholder="Ex.: Oi time, na reunião de hoje decidimos lançar a v2 em 15/12. Ana fica com o QA…",
        )
        col_example, col_upload, _, col_extract = st.columns([1.1, 1.1, 0.4, 1.3], vertical_alignment="center")
        col_example.button("Usar exemplo", on_click=load_example, use_container_width=True)
        with col_upload.popover("Enviar arquivo", use_container_width=True):
            st.file_uploader(
                "Arquivo .txt", type=["txt"], key="uploaded_file", on_change=load_uploaded_file,
            )
        if col_extract.button("Extrair dados", type="primary", use_container_width=True):
            if st.session_state.source_text.strip():
                with st.spinner("Extraindo..."):
                    try:
                        st.session_state.result = extract(st.session_state.source_text)
                    except Exception as error:
                        st.error(f"Erro: {error}")
            else:
                st.warning("Cole um texto ou use o exemplo antes de extrair.")

with right:
    result = st.session_state.result
    title_col, export_col = st.columns([3, 1], vertical_alignment="center")
    title_col.html('<h2 class="dx-h2">Resultado</h2>')
    export_col.download_button(
        "Exportar",
        data=result.model_dump_json(indent=2) if result else "",
        file_name="extraction.json",
        mime="application/json",
        disabled=result is None,
        use_container_width=True,
    )
    if result:
        st.html(render_result(result))
    else:
        st.html('<div class="dx-card dx-empty">O resultado aparece aqui depois que você clicar em '
                "<b>Extrair dados</b>.</div>")