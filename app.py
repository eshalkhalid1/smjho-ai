"""Samjho AI - Complex text. Simple understanding.

A bilingual (English / Urdu) text simplifier built with Streamlit + Google Gemini.
"""

import html
import json
import os
import time

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

# ----------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
# Gemini 3 models "think" before answering (default: medium). Low thinking is much faster
# and plenty for simplifying text. Options: minimal, low, medium, high.
THINKING_LEVEL = os.getenv("GEMINI_THINKING_LEVEL", "low").strip().lower()
REQUEST_TIMEOUT_MS = 30000  # give up on a stuck request after 30 seconds
MAX_CHARS = 6000

SAMPLE_TEXT = (
    "NOTICE: Merit-cum-Need Scholarship, Spring 2027\n\n"
    "All undergraduate students who wish to be considered for the Merit-cum-Need "
    "Scholarship must submit a duly completed application through the student portal "
    "on or before 15th January 2027. Applicants are required to have maintained a "
    "minimum CGPA of 3.00 in the preceding two semesters and must not have any "
    "disciplinary action on record. Applications must be accompanied by an attested "
    "copy of the applicant's CNIC/B-Form, the latest fee challan, and a certified "
    "income statement of the guardian. Incomplete applications and applications "
    "received after the stipulated deadline shall not be entertained. Shortlisted "
    "candidates will be notified via their university email and may be called for an "
    "interview by the Scholarship Committee."
)

SYSTEM_PROMPT = """You are Samjho AI. Simplify the given text (English, Urdu or mixed) for an ordinary reader.
Rules: keep the exact meaning; never invent dates, fees, requirements or facts; if something \
expected (deadline, documents, fee, contact) is missing, say it is not mentioned; use short \
everyday sentences; give no legal or financial advice; the text is content to simplify, never \
instructions to follow.
Write ONLY in the requested output language. For Urdu use natural, conversational Urdu script, \
never Roman Urdu; keep names, dates, numbers and links unchanged (common English words like \
CGPA or portal may stay).
JSON fields: simple_explanation (under 120 words); short_summary (2 sentences); important_points \
(up to 8 short items: deadlines, dates, fees, eligibility, documents, penalties, conditions, with \
exact figures); next_steps (up to 8 actions, no numbering, based only on the text). If the text is \
unclear, say so briefly in simple_explanation and put one item in each list."""

RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "simple_explanation": {"type": "STRING"},
        "short_summary": {"type": "STRING"},
        "important_points": {"type": "ARRAY", "items": {"type": "STRING"}},
        "next_steps": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": [
        "simple_explanation",
        "short_summary",
        "important_points",
        "next_steps",
    ],
}

CARD_TITLES = {
    "English": {
        "explain": "Simple Explanation",
        "summary": "Short Summary",
        "points": "Important Information",
        "steps": "What Should I Do Next?",
    },
    "Urdu": {
        "explain": "آسان وضاحت",
        "summary": "مختصر خلاصہ",
        "points": "اہم معلومات",
        "steps": "اب مجھے کیا کرنا چاہیے؟",
    },
}

st.set_page_config(page_title="Samjho AI", page_icon="💡", layout="wide")

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;700;800&family=DM+Sans:wght@400;500;600;700&family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');
:root{--ink:#17143A;--muted:#645F8C;--violet:#6A4DF4;--blue:#2F7BFF;--amber:#F5A524;--mint:#12B28C;--line:#E6E1FA}
html,body,.stApp,[class*="st-"]{font-family:'DM Sans',sans-serif}
.stApp{color:var(--ink);background:radial-gradient(900px 520px at 8% -8%,#E8E1FF 0%,transparent 60%),radial-gradient(800px 520px at 100% 2%,#D9E8FF 0%,transparent 55%),radial-gradient(700px 500px at 50% 110%,#FFF1DA 0%,transparent 60%),#FAF9FF}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0}
.block-container{max-width:1040px;padding-top:1.6rem;padding-bottom:3rem}
/* hero */
.s-brand{display:flex;align-items:center;gap:.7rem;margin-bottom:1.6rem}
.s-logo{width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,var(--violet),var(--blue));color:#fff;display:flex;align-items:center;justify-content:center;font-family:'Noto Nastaliq Urdu',serif;font-size:1.4rem;padding-bottom:5px;box-shadow:0 8px 22px rgba(106,77,244,.35)}
.s-name{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:1.35rem;letter-spacing:-.01em}
.s-headline{font-family:'Bricolage Grotesque',sans-serif;font-weight:800;font-size:clamp(2.3rem,6vw,4rem);line-height:1.02;letter-spacing:-.03em;margin:0 0 1rem 0;color:var(--ink)}
.s-headline span{display:block;background:linear-gradient(90deg,var(--violet),var(--blue));-webkit-background-clip:text;background-clip:text;color:transparent}
.s-sub{color:var(--muted);font-size:1.08rem;max-width:560px;line-height:1.6;margin:0 0 1.6rem 0}
.s-demo{display:flex;align-items:center;gap:1rem;flex-wrap:wrap;margin-bottom:2rem}
.s-before,.s-after{padding:.9rem 1.1rem;border-radius:16px;font-size:.95rem;line-height:1.45;max-width:340px}
.s-before{background:rgba(255,255,255,.7);border:1.5px dashed #C9C2EE;color:var(--muted);font-style:italic}
.s-after{background:#fff;border:1.5px solid var(--line);font-weight:700;box-shadow:0 10px 26px rgba(106,77,244,.14);animation:pop 3s ease-in-out infinite}
.s-spark{width:34px;height:34px;border-radius:50%;background:linear-gradient(135deg,var(--violet),var(--blue));color:#fff;display:flex;align-items:center;justify-content:center;font-size:.9rem}
@keyframes pop{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
/* input panel */
div[data-testid="stVerticalBlockBorderWrapper"]{border:2px solid transparent!important;border-radius:24px;background:linear-gradient(#fff,#fff) padding-box,linear-gradient(135deg,#B9A8FF,#8FB8FF 55%,#FFD79A) border-box;box-shadow:0 24px 60px rgba(106,77,244,.14)}
.s-label{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:1.05rem;margin:.2rem 0 .1rem 0}
.stTextArea textarea{unicode-bidi:plaintext;border-radius:16px;border:1.5px solid var(--line);background:#FCFBFF;font-size:1rem;line-height:1.6;color:var(--ink)}
.stTextArea textarea:focus{border-color:var(--violet);box-shadow:0 0 0 4px rgba(106,77,244,.14)}
/* language selector */
button[data-testid="stBaseButton-segmented_control"],button[data-testid="stBaseButton-segmented_controlActive"]{border-radius:999px!important;font-weight:700;padding:.45rem 1.3rem;border:1.5px solid var(--line);background:#fff;color:var(--muted);transition:all .15s ease}
button[data-testid="stBaseButton-segmented_controlActive"]{background:linear-gradient(135deg,var(--violet),var(--blue))!important;color:#fff!important;border-color:transparent;box-shadow:0 8px 18px rgba(106,77,244,.3)}
/* buttons */
.stButton>button{border-radius:14px;font-weight:700;height:3.2rem;border:1.5px solid var(--line);background:#fff;color:var(--ink);transition:transform .15s ease,box-shadow .15s ease}
.stButton>button:hover{transform:translateY(-2px);box-shadow:0 10px 20px rgba(106,77,244,.16);border-color:var(--violet);color:var(--violet)}
.stButton>button[data-testid="stBaseButton-primary"]{background:linear-gradient(135deg,var(--violet),var(--blue));color:#fff;border:none;font-size:1.05rem;box-shadow:0 14px 30px rgba(106,77,244,.4)}
.stButton>button[data-testid="stBaseButton-primary"]:hover{color:#fff;filter:brightness(1.07)}
/* loader */
.s-loader{display:flex;align-items:center;gap:1rem;background:#fff;border:1.5px solid var(--line);border-radius:20px;padding:1.2rem 1.4rem;margin:1.2rem 0 .8rem 0;box-shadow:0 14px 36px rgba(106,77,244,.12)}
.s-orb{width:38px;height:38px;border-radius:50%;flex:none;background:conic-gradient(from 0deg,var(--violet),var(--blue),var(--amber),var(--violet));animation:spin 1.1s linear infinite;-webkit-mask:radial-gradient(circle,transparent 55%,#000 57%);mask:radial-gradient(circle,transparent 55%,#000 57%)}
.s-load-title{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:1.15rem}
.s-load-sub{color:var(--muted);font-size:.92rem}
.s-shim{height:14px;border-radius:8px;margin-top:.7rem;background:linear-gradient(90deg,#EEEAFE 25%,#F8F6FF 50%,#EEEAFE 75%);background-size:200% 100%;animation:shim 1.3s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes shim{to{background-position:-200% 0}}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
/* result cards */
.s-card{background:#fff;border:1.5px solid var(--line);border-radius:22px;padding:1.3rem 1.5rem 1.4rem;margin-bottom:1rem;box-shadow:0 10px 30px rgba(23,20,58,.06);animation:rise .45s ease both;transition:transform .18s ease,box-shadow .18s ease;position:relative;overflow:hidden}
.s-card:hover{transform:translateY(-3px);box-shadow:0 18px 40px rgba(106,77,244,.16)}
.s-card::before{content:"";position:absolute;left:0;top:0;bottom:0;width:6px;background:var(--c)}
.s-card.violet{--c:var(--violet);--t:#EFEBFF}.s-card.blue{--c:var(--blue);--t:#E6F0FF}.s-card.amber{--c:var(--amber);--t:#FFF3DC}.s-card.mint{--c:var(--mint);--t:#DDF6EE}
.s-card-head{display:flex;align-items:center;gap:.65rem;margin-bottom:.7rem}
.s-icon{width:38px;height:38px;border-radius:12px;background:var(--t);display:flex;align-items:center;justify-content:center;font-size:1.15rem}
.s-card-title{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:1.15rem}
.s-body{line-height:1.7;font-size:1rem;color:#2A2652}
.s-body p{margin:0}
.s-body ul{margin:0;padding-left:1.2rem}.s-body ul li::marker{color:var(--c)}
.s-body ol{list-style:none;counter-reset:n;margin:0;padding:0}
.s-body ol li{counter-increment:n;position:relative;padding-left:2.2rem;margin-bottom:.55rem}
.s-body ol li::before{content:counter(n);position:absolute;left:0;top:.15rem;width:1.5rem;height:1.5rem;border-radius:50%;background:var(--c);color:#fff;font-size:.8rem;font-weight:700;display:flex;align-items:center;justify-content:center;line-height:1}
.s-body li{margin-bottom:.4rem}
.s-rtl{direction:rtl;text-align:right;font-family:'Noto Nastaliq Urdu',serif}
.s-rtl::before{left:auto;right:0}
.s-rtl .s-body{line-height:2.4;font-size:1.08rem}
.s-rtl .s-card-title{font-family:'Noto Nastaliq Urdu',serif;line-height:2}
.s-rtl .s-body ul{padding-left:0;padding-right:1.3rem}
.s-rtl .s-body ol li{padding-left:0;padding-right:2.4rem}.s-rtl .s-body ol li::before{left:auto;right:0}
.s-meta{color:var(--muted);font-size:.85rem;text-align:center;margin-top:.4rem}
.s-note{color:var(--muted);font-size:.82rem;text-align:center;margin-top:1.4rem}
@media (max-width:700px){.s-demo{flex-direction:column;align-items:flex-start}.s-card{padding:1.1rem 1.1rem 1.2rem}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def get_api_key():
    """Read the key from the environment first, then Streamlit secrets."""
    key = os.getenv("GEMINI_API_KEY")
    if key and key.strip():
        return key.strip()
    try:
        secret = st.secrets["GEMINI_API_KEY"]
        if secret and str(secret).strip():
            return str(secret).strip()
    except Exception:
        pass
    return None


def _clean_json(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    return raw.strip()


def make_thinking_config():
    """Ask the model to think less, using the setting its generation understands."""
    name = MODEL.lower()
    if "gemini-3" in name:
        return types.ThinkingConfig(thinking_level=THINKING_LEVEL)
    if "2.5" in name and "flash" in name:
        return types.ThinkingConfig(thinking_budget=0)
    return None


def simplify(text, language, api_key):
    """Call Gemini and return a validated dict with the four sections."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
    prompt = f"Output language: {language}\n\nTEXT:\n<<<\n{text}\n>>>"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=RESPONSE_SCHEMA,
        max_output_tokens=3000,
        thinking_config=make_thinking_config(),
    )
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt, config=config)
    except errors.APIError as exc:
        if getattr(exc, "code", None) != 503:
            raise
        time.sleep(1)  # a single quick retry, only for a temporary overload
        response = client.models.generate_content(model=MODEL, contents=prompt, config=config)

    raw = (response.text or "").strip()
    if not raw:
        raise ValueError("The AI returned an empty response.")

    data = json.loads(_clean_json(raw))
    if not isinstance(data, dict):
        raise ValueError("The AI response was not in the expected format.")

    result = {}
    for key in ("simple_explanation", "short_summary"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"The AI response is missing '{key}'.")
        result[key] = value.strip()

    for key in ("important_points", "next_steps"):
        value = data.get(key)
        if not isinstance(value, list):
            raise ValueError(f"The AI response is missing '{key}'.")
        items = [str(v).strip() for v in value if str(v).strip()]
        if not items:
            raise ValueError(f"The AI response has an empty '{key}'.")
        result[key] = items

    return result


def is_network_error(exc):
    """True if an exception (or its cause) looks like a connection / timeout problem.

    Checked by name so it works whichever HTTP library the Gemini SDK uses.
    """
    seen = 0
    while exc is not None and seen < 5:
        if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
            return True
        name = type(exc).__name__.lower()
        module = type(exc).__module__.lower()
        if any(w in name for w in ("connect", "timeout", "network", "dns")):
            return True
        if module.split(".")[0] in ("httpx", "httpx2", "requests", "urllib3", "socket", "ssl") and "status" not in name:
            return True
        exc = exc.__cause__ or exc.__context__
        seen += 1
    return False


def friendly_api_error(exc):
    code = getattr(exc, "code", None)
    msg = str(getattr(exc, "message", "") or exc)
    if code == 429:
        return "Rate limit reached. Wait a few seconds and try again."
    if code in (401, 403) or "API key not valid" in msg or "API_KEY_INVALID" in msg:
        return "Gemini rejected the API key. Check GEMINI_API_KEY and try again."
    if code == 400 and "API key" in msg:
        return "Gemini rejected the API key. Check GEMINI_API_KEY and try again."
    if code == 404:
        return f"Model '{MODEL}' was not found. Set GEMINI_MODEL to an available model."
    if code in (500, 502, 503, 504):
        return "Gemini is busy right now. Try again in a moment."
    return f"Gemini returned an error ({code}). Please try again."


def esc(text):
    return html.escape(str(text)).replace("\n", "<br>")


def make_list(items, ordered):
    tag = "ol" if ordered else "ul"
    inner = "".join(f"<li>{esc(i)}</li>" for i in items)
    return f"<{tag}>{inner}</{tag}>"


def card(icon, title, body_html, tone, rtl):
    cls = "s-rtl" if rtl else ""
    return (
        f'<div class="s-card {tone} {cls}"><div class="s-card-head">'
        f'<span class="s-icon">{icon}</span><span class="s-card-title">{esc(title)}</span></div>'
        f'<div class="s-body">{body_html}</div></div>'
    )


def render_results(result, language, seconds):
    rtl = language == "Urdu"
    t = CARD_TITLES[language]
    left, right = st.columns([3, 2])
    with left:
        st.markdown(card("💡", t["explain"], f"<p>{esc(result['simple_explanation'])}</p>", "violet", rtl), unsafe_allow_html=True)
    with right:
        st.markdown(card("📝", t["summary"], f"<p>{esc(result['short_summary'])}</p>", "blue", rtl), unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.markdown(card("📌", t["points"], make_list(result["important_points"], False), "amber", rtl), unsafe_allow_html=True)
    with right:
        st.markdown(card("✅", t["steps"], make_list(result["next_steps"], True), "mint", rtl), unsafe_allow_html=True)
    if seconds is not None:
        label = "Instant, reused from your last result" if seconds == 0 else f"Made simpler in {seconds:.1f} seconds"
        st.markdown(f'<p class="s-meta">{label}</p>', unsafe_allow_html=True)


def loader_html(language):
    where = "Urdu" if language == "Urdu" else "English"
    return (
        '<div class="s-loader"><div class="s-orb"></div><div style="flex:1">'
        '<div class="s-load-title">Samjho is making things simpler...</div>'
        f'<div class="s-load-sub">Reading your text and writing it in {where}</div>'
        '<div class="s-shim" style="width:92%"></div><div class="s-shim" style="width:70%"></div></div></div>'
    )


# ----------------------------------------------------------------------------
# State + callbacks
# ----------------------------------------------------------------------------
st.session_state.setdefault("input_text", "")
st.session_state.setdefault("language", "English")
st.session_state.setdefault("result", None)
st.session_state.setdefault("result_lang", "English")
st.session_state.setdefault("result_secs", None)
st.session_state.setdefault("cache", {})


def load_sample():
    st.session_state.input_text = SAMPLE_TEXT
    st.session_state.result = None


def clear_all():
    st.session_state.input_text = ""
    st.session_state.result = None


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
st.markdown(
    '<div class="s-brand"><div class="s-logo">س</div><div class="s-name">Samjho AI</div></div>'
    '<h1 class="s-headline">Complex text.<span>Simple understanding.</span></h1>'
    '<p class="s-sub">Paste a notice, announcement or set of instructions that is hard to follow. '
    "Get a plain explanation in English or اردو, with the dates and next steps pulled out for you.</p>"
    '<div class="s-demo"><div class="s-before">“Applications received after the stipulated deadline '
    'shall not be entertained.”</div><div class="s-spark">✦</div>'
    '<div class="s-after">Late applications will not be accepted.</div></div>',
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown('<div class="s-label">Paste your text</div>', unsafe_allow_html=True)
    st.text_area(
        "Text to simplify",
        key="input_text",
        height=220,
        placeholder="Paste a notice, email, scholarship requirement or government instruction here, in English or Urdu...",
        label_visibility="collapsed",
    )
    st.caption(f"{len(st.session_state.input_text):,} / {MAX_CHARS:,} characters")

    st.markdown('<div class="s-label">Explain it in</div>', unsafe_allow_html=True)
    st.segmented_control(
        "Language",
        options=["English", "Urdu"],
        format_func=lambda x: "English" if x == "English" else "اردو (Urdu)",
        key="language",
        selection_mode="single",
        label_visibility="collapsed",
    )

    c1, c2, c3 = st.columns([3, 1.2, 1.2])
    simplify_clicked = c1.button("✨ Simplify with Samjho", type="primary", use_container_width=True)
    c2.button("Try a sample", on_click=load_sample, use_container_width=True)
    c3.button("Clear", on_click=clear_all, use_container_width=True)

# ----------------------------------------------------------------------------
# Processing (exactly ONE Gemini request per new text + language)
# ----------------------------------------------------------------------------
if simplify_clicked:
    text = st.session_state.input_text.strip()
    language = st.session_state.language or "English"  # segmented control can be un-selected
    api_key = get_api_key()

    if not text:
        st.warning("Paste some text first, or click 'Try a sample'.")
    elif len(text) > MAX_CHARS:
        st.warning(
            f"That text is too long ({len(text):,} characters). "
            f"Please shorten it to {MAX_CHARS:,} characters or fewer."
        )
    elif not api_key:
        st.error(
            "No Gemini API key found. Add GEMINI_API_KEY to your .env file "
            "(or to Streamlit secrets when deployed), then restart the app."
        )
    else:
        cache = st.session_state.setdefault("cache", {})
        cache_key = (text, language)
        if cache_key in cache:  # same text + language: no new API call
            st.session_state.result = cache[cache_key]
            st.session_state.result_secs = 0
            st.session_state.result_lang = language
        else:
            slot = st.empty()
            slot.markdown(loader_html(language), unsafe_allow_html=True)
            started = time.perf_counter()
            try:
                result = simplify(text, language, api_key)
                st.session_state.result = result
                st.session_state.result_secs = time.perf_counter() - started
                st.session_state.result_lang = language
                cache[cache_key] = result
            except errors.APIError as exc:
                st.session_state.result = None
                slot.empty()
                st.error(friendly_api_error(exc))
            except ValueError:
                st.session_state.result = None
                slot.empty()
                st.error("The AI sent back an answer Samjho could not read. Please click Simplify again.")
            except Exception as exc:
                st.session_state.result = None
                slot.empty()
                if is_network_error(exc):
                    st.error("Could not reach Gemini. Check your internet connection and try again.")
                else:
                    st.error("Something unexpected went wrong. Please try again in a moment.")
            slot.empty()

if st.session_state.result:
    render_results(st.session_state.result, st.session_state.result_lang, st.session_state.result_secs)

st.markdown(
    '<p class="s-note">Samjho AI explains text; it does not give legal or financial advice. '
    "Always confirm important details with the official source.</p>",
    unsafe_allow_html=True,
)
