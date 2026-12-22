"""AgroNova's Streamlit entry point."""

import html
import re
import time
from uuid import uuid4

import pandas as pd
import streamlit as st

from farming import (
    CASES,
    CHECKLIST,
    DEFAULT_MODEL,
    DEFAULT_STEPS,
    DEFAULT_TEMPERATURE,
    EXTENSION,
    LOCAL_CHECK,
    MAX_STEPS,
    PREFERENCES,
    SEASONS,
    SOILS,
    STAGES,
    GeminiError,
    case_context,
    case_sources,
    conflicting_example,
    generate,
    parse_advice,
)
from pilot import load_session, record, save_feedback, save_session, totals
from settings import gemini_settings

st.set_page_config(page_title="AgroNova | Smart Farming Assistant", page_icon="🌱", layout="wide")

st.html("""
<style>
.block-container {max-width: 1180px; padding: 1.65rem 2.2rem 3.2rem}
header[data-testid="stHeader"] {background: transparent}
.st-key-farmForm, .st-key-advicePanel {
  background: linear-gradient(180deg, #fffefb 0%, #fcfbf4 100%);
  border-radius: 1.1rem !important;
  border: 1px solid #d9e3d2 !important;
  box-shadow: 0 2px 4px rgb(19 55 40 / 0.04), 0 14px 34px rgb(19 55 40 / 0.06);
}
.st-key-farmForm {padding: 1.4rem 1.45rem !important}
.st-key-advicePanel {padding: 1.4rem 1.45rem !important}
.topbar {display:flex; align-items:center; justify-content:space-between; gap:.75rem; margin-bottom:1rem; flex-wrap:wrap}
.brand {display:flex; align-items:center; gap:.7rem; font-weight:800; font-size:1.18rem; letter-spacing:-.025em; color:#153426}
.brand-icon {background:linear-gradient(135deg,#18422d,#378251); color:#f7fae9; display:grid; place-items:center; width:2.25rem;
             height:2.25rem; border-radius:.7rem; font-size:1.05rem; box-shadow:0 4px 12px rgb(31 94 58 / 0.28)}
.status-pill {font-size:.78rem; font-weight:700; padding:.34rem .85rem; border-radius:999px; border:1px solid #bfe0c6;
              background:linear-gradient(180deg,#f1faef,#e3f4e3); color:#174a2c; display:inline-flex; align-items:center; gap:.45rem;
              box-shadow:0 2px 8px rgb(34 107 63 / 0.10)}
.status-pill.offline {background:linear-gradient(180deg,#fbf6e7,#f5ebd0); border-color:#e5d2a4; color:#6b4e14; box-shadow:none}
.status-dot {width:.52rem; height:.52rem; border-radius:50%; background:#23944c; display:inline-block; box-shadow:0 0 0 3px rgb(35 148 76 / 0.18)}
.status-pill.offline .status-dot {background:#c28718; box-shadow:none}
@media (prefers-reduced-motion: no-preference) {
  .status-pill:not(.offline) .status-dot {animation: pulse-dot 2.4s ease-in-out infinite}
}
@keyframes pulse-dot {
  0%, 100% {box-shadow: 0 0 0 2px rgb(35 148 76 / 0.22)}
  50% {box-shadow: 0 0 0 6px rgb(35 148 76 / 0.05)}
}
.hero {background:linear-gradient(125deg,#0d2b1f 0%,#194732 52%,#2c6d4c 100%); color:#f5f5e9; border-radius:1.35rem;
       padding:2.35rem 2.55rem; margin-bottom:1.1rem; position:relative; overflow:hidden;
       box-shadow:0 16px 38px rgb(13 43 31 / 0.20)}
.hero:before {content:""; position:absolute; top:-4rem; right:10%; width:20rem; height:20rem; border-radius:50%;
              background:radial-gradient(circle, rgb(184 226 146 / 0.22) 0%, transparent 70%); pointer-events:none}
.hero:after {content:""; position:absolute; right:-5rem; bottom:-14rem; width:35rem; height:35rem;
             border-radius:50%; transform:rotate(-20deg);
             background:repeating-radial-gradient(ellipse at center, transparent 0 17px,#dce5ae34 18px 19px,transparent 20px 26px);
             pointer-events:none}
.hero-content {position:relative; z-index:1; max-width:45rem}
.hero h1 {font-family:Georgia,serif; font-size:clamp(1.9rem,1.3rem + 2.8vw,3.5rem); font-weight:400;
          color:#fcfaf0; margin:0; padding:0; line-height:1.05; letter-spacing:-.045em; text-shadow:0 2px 12px rgb(0 0 0 / 0.16)}
.hero p {color:#e7f2dd; margin:.9rem 0 0; max-width:39rem; font-size:1.03rem; line-height:1.55}
.regions {margin-top:1.25rem; display:flex; flex-wrap:wrap; gap:.5rem}
.regions span {border:1px solid #e7f2cf66; background:rgb(255 255 255 / 0.10); backdrop-filter:blur(8px);
               color:#f6f9ec; border-radius:999px; font-size:.79rem; font-weight:600; padding:.34rem .82rem}
.onboarding {display:grid; gap:.8rem; margin-bottom:.75rem}
.onboarding-head {padding:1.1rem 1.2rem; background:linear-gradient(135deg,#f1f6eb,#f8faf3); border:1px solid #d7e3cf; border-radius:.9rem; color:#1d3b2b}
.onboarding-head strong {display:block; margin-bottom:.25rem; font-size:1.05rem}
.onboarding-head p {margin:0; font-size:.93rem; line-height:1.45; color:#355243}
.guide-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:.65rem}
.guide-step {background:#fcfcf7; border:1px solid #dde6d6; border-radius:.85rem; padding:.85rem .9rem;
             transition:transform 180ms ease-out, box-shadow 180ms ease-out, border-color 180ms ease-out}
.guide-num {display:inline-grid; place-items:center; width:1.45rem; height:1.45rem; border-radius:999px;
            background:linear-gradient(135deg,#245e3b,#3b8856); color:#fff; font-size:.76rem; font-weight:700; margin-bottom:.4rem}
.guide-step strong {display:block; font-size:.89rem; color:#163426; margin-bottom:.15rem}
.guide-step span {display:block; font-size:.81rem; color:#496154; line-height:1.38}
.advice-header {display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.5rem; margin-bottom:.55rem}
.advice-label {background:#dff0dc; color:#1d4a2b; padding:.28rem .78rem; border-radius:999px;
               display:inline-block; font-size:.77rem; font-weight:700; letter-spacing:.01em}
.advice-label.live {background:linear-gradient(135deg,#d6f3e4,#c7ebd9); color:#0f4a34; border:1px solid #a3d9bf;
                    box-shadow:0 2px 8px rgb(20 96 66 / 0.12)}
.model-chip {font-size:.75rem; font-weight:600; color:#475f51; background:#eff3e8; border:1px solid #dce4d4; padding:.24rem .65rem; border-radius:999px}
.advice-meta {font-size:1.06rem; font-weight:700; color:#153426; margin:0 0 .45rem}
.context-chips {display:flex; flex-wrap:wrap; gap:.35rem; margin-bottom:.8rem}
.context-chip {font-size:.74rem; font-weight:600; color:#2b4f3b; background:#f0f5ea; border:1px solid #dbe5d3;
               padding:.2rem .58rem; border-radius:999px}
.advice-summary {background:linear-gradient(135deg,#f1f7ec,#f7faf2); border-left:4px solid #2e7849; border-radius:.65rem;
                 padding:.9rem 1.05rem; margin-bottom:.9rem; color:#193527; font-size:.96rem; line-height:1.58}
.step-list {display:grid; gap:.7rem; margin:.45rem 0 .95rem}
.step-card {background:#fcfcf8; border:1px solid #dce6d5; border-radius:.9rem; padding:.9rem 1rem;
            box-shadow:0 1px 3px rgb(25 55 43 / 0.04);
            transition:transform 180ms ease-out, box-shadow 180ms ease-out, border-color 180ms ease-out}
.step-head {display:flex; align-items:flex-start; gap:.7rem}
.step-num {flex:0 0 auto; width:1.7rem; height:1.7rem; border-radius:999px;
           background:linear-gradient(135deg,#1d5233,#388252); color:#fbf9e9;
           display:grid; place-items:center; font-size:.82rem; font-weight:700; margin-top:.05rem;
           box-shadow:0 2px 6px rgb(29 82 51 / 0.25)}
.step-action {font-weight:650; color:#153325; font-size:.96rem; line-height:1.45}
.step-why {margin:.5rem 0 0 2.4rem; padding:.5rem .78rem; background:#f1f5eb; border-radius:.55rem;
           font-size:.87rem; color:#2f4c3d; line-height:1.48; border-left:2px solid #9dc4a8}
.step-why strong {color:#1f4d32}
.callout-card {border-radius:.8rem; padding:.8rem .95rem; margin-bottom:.7rem; font-size:.9rem; line-height:1.48}
.callout-card strong {display:block; margin-bottom:.2rem; font-size:.82rem; text-transform:uppercase; letter-spacing:.04em}
.callout-season {background:linear-gradient(135deg,#edf6eb,#f4faf2); border:1px solid #cfe2cb; color:#1c432c}
.callout-verify {background:linear-gradient(135deg,#fcf7e8,#fdf9ee); border:1px solid #ead8ad; color:#574011}
[data-testid="stMetric"] {
  background:#fffefa; border:1px solid #dce4d6; border-radius:.85rem; padding:.75rem .9rem;
  box-shadow:0 1px 3px rgb(25 55 43 / 0.04);
}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button, .stLinkButton > a {
  border-radius:.7rem !important;
  transition:transform 150ms ease-out, box-shadow 150ms ease-out !important;
}
.stButton > button:active, .stFormSubmitButton > button:active, .stDownloadButton > button:active {transform:scale(0.985)}
:where(.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button, .stLinkButton > a):focus-visible {
  outline:2px solid #235737 !important; outline-offset:2px !important;
}
@media (prefers-reduced-motion: no-preference) {
  .guide-step:hover, .step-card:hover {transform:translateY(-2px); border-color:#b7cfb8; box-shadow:0 8px 20px rgb(25 55 43 / 0.08)}
  .stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover, .stLinkButton > a:hover {
    transform:translateY(-1px); box-shadow:0 4px 12px rgb(25 55 43 / 0.10);
  }
  .advice-summary, .step-card, .callout-card {animation:card-enter 260ms ease-out both}
}
@keyframes card-enter {
  from {opacity:0; translate:0 8px}
  to {opacity:1; translate:0 0}
}
@media (max-width:640px) {
  .block-container {padding:1.05rem .85rem 2rem}
  .hero {padding:1.45rem 1.35rem; border-radius:1rem}
  .hero:after {opacity:.55; right:-17rem}
  .st-key-farmForm, .st-key-advicePanel {padding:.95rem !important}
  .step-why {margin-left:0; margin-top:.5rem}
}
</style>
""")

try:
    cloud_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    cloud_model = str(st.secrets.get("GEMINI_MODEL", "")).strip()
except FileNotFoundError:
    cloud_key = ""
    cloud_model = ""

local_key, local_model = gemini_settings()
api_key = cloud_key or local_key
model = cloud_model or local_model or DEFAULT_MODEL

status_class = "status-pill" if api_key else "status-pill offline"
status_text = "Gemini Live Ready" if api_key else "Sample Mode · API Key Needed"
st.html(f"""
<div class="topbar">
  <div class="brand"><span class="brand-icon" aria-hidden="true">🌱</span>AgroNova</div>
  <span class="{status_class}"><span class="status-dot" aria-hidden="true"></span>{status_text}</span>
</div>
<section class="hero">
  <div class="hero-content">
    <h1>Smart Farming Assistant</h1>
    <p>Ask about your crop and field conditions. Get practical next steps, the reason behind each one, and what to check locally.</p>
    <div class="regions" aria-label="Pilot countries"><span>🇮🇳 India</span><span>🇬🇭 Ghana</span><span>🇨🇦 Canada</span></div>
  </div>
</section>
""")

if "sid" not in st.session_state:
    raw_sid = str(st.query_params.get("sid", "")).strip()
    sid = raw_sid if re.fullmatch(r"[A-Za-z0-9_-]{8,64}", raw_sid) else uuid4().hex[:16]
    st.session_state.sid = sid
    if raw_sid != sid:
        st.query_params["sid"] = sid

if "session_loaded" not in st.session_state:
    st.session_state.session_loaded = True
    saved_state = load_session(st.session_state.sid)
    if saved_state:
        saved_form = saved_state.get("form")
        if isinstance(saved_form, dict):
            if saved_form.get("country") in EXTENSION:
                st.session_state.country = saved_form["country"]
            if isinstance(saved_form.get("region"), str):
                st.session_state.region = saved_form["region"]
            if isinstance(saved_form.get("crop"), str):
                st.session_state.crop = saved_form["crop"]
            if saved_form.get("stage") in STAGES:
                st.session_state.stage = saved_form["stage"]
            if saved_form.get("soil") in SOILS:
                st.session_state.soil = saved_form["soil"]
            if saved_form.get("season") in SEASONS:
                st.session_state.season = saved_form["season"]
            if isinstance(saved_form.get("preferences"), list):
                st.session_state.preferences = [p for p in saved_form["preferences"] if p in PREFERENCES]
            if isinstance(saved_form.get("question"), str):
                st.session_state.question = saved_form["question"]
        if isinstance(saved_state.get("recent_answers"), list):
            st.session_state.recent_answers = saved_state["recent_answers"][:12]
        if isinstance(saved_state.get("answer"), dict):
            st.session_state.answer = saved_state["answer"]

if "recent_answers" not in st.session_state:
    previous = st.session_state.get("answer")
    if previous:
        previous["id"] = uuid4().hex
        previous["rated"] = st.session_state.get("rated_answer") == st.session_state.get("answer_sequence")
    st.session_state.recent_answers = [previous] if previous else []


def persist_session():
    state = {
        "form": {
            "country": st.session_state.get("country", "India"),
            "region": st.session_state.get("region", ""),
            "crop": st.session_state.get("crop", ""),
            "stage": st.session_state.get("stage", STAGES[0]),
            "soil": st.session_state.get("soil", SOILS[0]),
            "season": st.session_state.get("season", SEASONS[0]),
            "preferences": list(st.session_state.get("preferences", [])),
            "question": st.session_state.get("question", ""),
        },
        "answer": st.session_state.get("answer"),
        "recent_answers": st.session_state.get("recent_answers", [])[:12],
    }
    save_session(st.session_state.sid, state)


def show_answer(advice, context, sources, mode, *, model_version="", elapsed_ms=None):
    answer = {
        "id": uuid4().hex,
        "advice": advice,
        "context": context,
        "sources": sources,
        "mode": mode,
        "model_version": model_version,
        "rated": False,
    }
    st.session_state.answer = answer
    st.session_state.recent_answers = [answer, *st.session_state.recent_answers[:11]]
    saved = record(context["country"], mode, "answer", elapsed_ms=elapsed_ms)
    st.session_state.pilot_unavailable = not saved
    persist_session()


def load_example(case):
    context = case_context(case)
    for key, value in context.items():
        st.session_state[key] = value
    st.session_state.pop("form_message", None)
    show_answer(case["example"], context, case["sources"], "Sample")


def clear_question():
    st.session_state.question = ""
    st.session_state.pop("form_message", None)
    st.session_state.pop("answer", None)
    persist_session()


def show_previous(answer):
    st.session_state.pop("form_message", None)
    st.session_state.answer = answer
    for key, value in answer.get("context", {}).items():
        st.session_state[key] = value
    persist_session()


def advice_text(answer):
    context = answer["context"]
    advice = answer["advice"]
    lines = [
        "AgroNova · Field advice",
        f"{context['region']}, {context['country']} · {context['crop']}",
        "Source-checked sample" if answer["mode"] == "Sample" else "Gemini response",
        "",
        f"Question answered: {context['question']}",
        "",
        advice["summary"],
        "",
    ]
    for number, step in enumerate(advice["steps"], start=1):
        lines.extend((f"{number}. {step['action']}", f"   Why it helps: {step['why']}", ""))
    if advice.get("season_tip"):
        lines.extend((f"Season check: {advice['season_tip']}", ""))
    lines.extend((f"Check locally: {advice['verify']}", LOCAL_CHECK))
    for source in answer["sources"]:
        lines.append(f"{source['label']} — {source['url']}")
    return "\n".join(lines) + "\n"


def render_feedback(answer):
    if answer["rated"]:
        st.success("Feedback submitted. Thank you.")
        return

    answer_id = answer["id"]
    with st.expander("Rate this advice"):
        with st.form(f"feedback_{answer_id}", border=False):
            st.markdown("**Was this advice helpful?**")
            thumbs = st.feedback("thumbs", key=f"thumbs_{answer_id}")
            comment = st.text_area(
                "Comment (optional)", max_chars=500, height=90,
                placeholder="What helped, or what was missing? Leave out personal details.",
                key=f"comment_{answer_id}",
            )
            with st.expander("Quality checklist (optional)"):
                choices = [
                    st.radio(label, ("Yes", "No"), index=None, horizontal=True, key=f"{key}_{answer_id}")
                    for key, label in CHECKLIST
                ]
            if st.form_submit_button("Submit feedback"):
                if thumbs is None:
                    st.warning("Choose thumbs up or thumbs down before submitting.")
                elif any(choice is not None for choice in choices) and None in choices:
                    st.warning("Answer all five checklist items, or leave the checklist blank.")
                else:
                    score = choices.count("Yes") if None not in choices else None
                    saved = save_feedback(
                        answer_id, answer["context"]["country"], answer["mode"], thumbs, comment.strip(),
                        checklist=score,
                    )
                    if saved:
                        answer["rated"] = True
                        for item in st.session_state.recent_answers:
                            if item.get("id") == answer_id:
                                item["rated"] = True
                        persist_session()
                        st.rerun()
                    st.warning("Feedback could not be saved. Please try again.")


with st.sidebar:
    st.subheader("Advice settings")
    simple_language = st.toggle(
        "Simple language", value=True, help="Uses everyday terms and short sentences in live answers."
    )
    temperature = st.slider(
        "Temperature", 0.0, 2.0, DEFAULT_TEMPERATURE, step=0.1,
        help="Lower values make supported Gemini models less variable. The default is 1.0.",
    )
    max_steps = st.slider(
        "Response length (steps)", 1, MAX_STEPS, DEFAULT_STEPS,
        help="Sets the maximum number of numbered actions in a live answer.",
    )

field_column, advice_column = st.columns([1.06, 1], gap="medium")
with field_column:
    with st.form("farmForm", border=True):
        st.subheader("Ask about your field")
        geo, plant = st.columns(2)
        with geo:
            country = st.selectbox("Country", tuple(EXTENSION), key="country")
            region = st.text_input(
                "District or province", placeholder="e.g. Bikaner, Rajasthan", max_chars=100, key="region"
            )
            soil = st.selectbox("Soil type", SOILS, key="soil")
        with plant:
            crop = st.text_input("Crop", placeholder="e.g. Pearl millet", max_chars=70, key="crop")
            stage = st.selectbox("Crop stage", STAGES, key="stage")
            season = st.selectbox("Month or season", SEASONS, key="season")
        preferences = st.multiselect(
            "Farming preferences", PREFERENCES, placeholder="Select any that apply", key="preferences"
        )
        question = st.text_area(
            "What would you like help with?",
            placeholder="Describe what you see, when it started, or what you plan to grow.",
            max_chars=900,
            key="question",
            height=100,
        )
        ask_column, clear_column = st.columns([1.45, 1])
        with ask_column:
            submitted = st.form_submit_button("Get farm advice", type="primary", width="stretch")
        with clear_column:
            st.form_submit_button("Clear question", on_click=clear_question, width="stretch")
        if api_key:
            st.caption("Field details go to Gemini. Leave out names and exact addresses.")
        else:
            st.caption("Live Gemini needs an API key. You can try the field examples below.")

    with st.expander("Field examples", expanded=True):
        for sample_country, sample_column in zip(EXTENSION, st.columns(len(EXTENSION))):
            with sample_column:
                st.markdown(f"**{sample_country}**")
                for case in CASES:
                    if case["country"] == sample_country:
                        st.button(
                            case["title"], key=f"sample_{case['id']}", on_click=load_example, args=(case,),
                            width="stretch",
                        )

    if submitted:
        details = {
            "country": country,
            "region": region.strip(),
            "crop": crop.strip(),
            "stage": stage,
            "soil": soil,
            "season": season,
            "preferences": preferences,
            "question": question.strip(),
        }
        st.session_state.pop("form_message", None)
        st.session_state.pop("answer", None)
        original, changed_field = conflicting_example(details)
        if not details["region"] or not details["crop"] or not details["question"]:
            st.session_state.form_message = "Enter a district or province, a crop, and your farming question."
        elif original:
            st.session_state.form_message = (
                f"The question is still from the “{original['title']}” example. "
                f"The example uses {original[changed_field]} for {changed_field}. "
                f"Your form uses {details[changed_field]}. "
                "Edit the question or select Clear question to start again."
            )
        elif not api_key:
            st.session_state.form_message = "Live Gemini is awaiting setup. Open a field example to see formatted advice."
        else:
            sources = case_sources(details)
            started = time.monotonic()
            try:
                with st.spinner("Preparing advice for your field…"):
                    raw, model_version = generate(
                        api_key, model, details, notes=[source["fact"] for source in sources],
                        simple_language=simple_language, temperature=temperature, max_steps=max_steps,
                    )
                    advice = parse_advice(raw, max_steps=max_steps)
                    elapsed = round((time.monotonic() - started) * 1000)
                    show_answer(advice, details, sources, "Gemini", model_version=model_version, elapsed_ms=elapsed)
            except GeminiError as error:
                st.session_state.form_message = str(error)
                saved = record(country, "Gemini", "error")
                st.session_state.pilot_unavailable = not saved
        persist_session()

    if message := st.session_state.get("form_message"):
        st.warning(message)

with st.sidebar:
    with st.expander("Session history"):
        if not st.session_state.recent_answers:
            st.caption("Your answers will appear here during this session.")
        for past_answer in st.session_state.recent_answers:
            old_context = past_answer["context"]
            st.button(
                f"{old_context['crop']} · {old_context['region']} · {past_answer['mode']}",
                key=f"history_{past_answer['id']}", on_click=show_previous, args=(past_answer,),
                width="stretch",
            )

with advice_column:
    with st.container(border=True, key="advicePanel"):
        st.subheader("Field advice")
        answer = st.session_state.get("answer")
        if answer is None:
            st.html("""
            <div class="onboarding">
              <div class="onboarding-head">
                <strong>Start with your field details</strong>
                <p>Fill out the form on the left or click a country example below to preview structured advice.</p>
              </div>
              <div class="guide-grid">
                <div class="guide-step"><span class="guide-num">1</span><strong>Set context</strong><span>Choose country, crop, stage, soil, and season.</span></div>
                <div class="guide-step"><span class="guide-num">2</span><strong>Ask clearly</strong><span>Describe symptoms or your planting question.</span></div>
                <div class="guide-step"><span class="guide-num">3</span><strong>Review &amp; check</strong><span>Get ordered steps, reasons, and local checks.</span></div>
              </div>
            </div>
            """)
            st.caption(LOCAL_CHECK)
        else:
            context = answer["context"]
            advice = answer["advice"]
            is_sample = answer["mode"] == "Sample"
            badge = "Source-checked sample" if is_sample else "Gemini response"
            badge_class = "advice-label" if is_sample else "advice-label live"
            model_chip = f'<span class="model-chip">Model: {html.escape(answer["model_version"])}</span>' if answer["model_version"] else ""
            meta = f"{html.escape(context['region'])}, {html.escape(context['country'])} · {html.escape(context['crop'])}"
            chip_values = [
                v for v in (context.get("stage"), context.get("soil"), context.get("season"))
                if v and v != "Unsure"
            ] + list(context.get("preferences") or [])
            chips_html = "".join(f'<span class="context-chip">{html.escape(item)}</span>' for item in chip_values)
            chips_block = f'<div class="context-chips">{chips_html}</div>' if chips_html else ""
            st.html(
                f'<div class="advice-header"><span class="{badge_class}">{badge}</span>{model_chip}</div>'
                f'<p class="advice-meta">{meta}</p>{chips_block}'
            )
            with st.expander("Question answered"):
                st.text(context["question"])
            steps_html = "".join(
                f'<article class="step-card">'
                f'<div class="step-head"><span class="step-num">{number}</span>'
                f'<div class="step-action">{html.escape(step["action"])}</div></div>'
                f'<div class="step-why"><strong>Why it helps:</strong> {html.escape(step["why"])}</div>'
                f'</article>'
                for number, step in enumerate(advice["steps"], start=1)
            )
            season_html = (
                f'<div class="callout-card callout-season"><strong>🌦️ Season check</strong>{html.escape(advice["season_tip"])}</div>'
                if advice.get("season_tip")
                else ""
            )
            st.html(
                f'<div class="advice-summary">{html.escape(advice["summary"])}</div>'
                f'<div class="step-list">{steps_html}</div>'
                f'{season_html}'
                f'<div class="callout-card callout-verify"><strong>🔍 Check locally</strong>{html.escape(advice["verify"])}</div>'
            )
            st.caption(LOCAL_CHECK)
            if answer["sources"]:
                with st.expander("References for this field case"):
                    for source in answer["sources"]:
                        st.link_button(source["label"], source["url"], width="stretch")
            label, link = EXTENSION[context["country"]]
            st.link_button(label, link, width="stretch")
            st.download_button(
                "Download advice", advice_text(answer), "agronova-advice.txt", mime="text/plain",
                on_click="ignore", width="stretch",
            )
            render_feedback(answer)

if st.session_state.get("pilot_unavailable"):
    st.caption("Pilot counters are temporarily unavailable.")

with st.expander("Pilot activity"):
    st.caption("Totals for this app instance. Gemini queries include successful answers and API errors.")
    activity = totals()
    if activity is None:
        st.caption("Pilot activity is temporarily unavailable.")
    elif not activity:
        st.caption("Activity appears after someone opens an example or requests a Gemini answer.")
    else:
        table = pd.DataFrame([
            {
                "Country": country,
                "Mode": mode,
                "Queries": answers + errors if mode == "Gemini" else 0,
                "Answers": answers,
                "Errors": errors,
                "Ratings": ratings,
                "Thumbs up": up,
                "Thumbs down": down,
                "Avg. seconds": round(latency / 1000, 1) if latency is not None else None,
                "Checklist / 5": round(score, 1) if score is not None else None,
            }
            for country, mode, answers, errors, ratings, up, down, latency, score in activity
        ])
        total_answers = int(table["Answers"].sum())
        gemini_queries = int(table["Queries"].sum())
        total_ratings = int(table["Ratings"].sum())
        avg_score = table["Checklist / 5"].dropna()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total answers", total_answers)
        m2.metric("Gemini queries", gemini_queries)
        m3.metric("Ratings submitted", total_ratings)
        m4.metric("Avg. checklist", f"{avg_score.mean():.1f} / 5" if not avg_score.empty else "—")
        st.dataframe(table, hide_index=True, width="stretch")
