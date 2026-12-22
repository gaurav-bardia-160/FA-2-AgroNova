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
.block-container {max-width: 1180px; padding: 1.75rem 2.2rem 3.2rem}
header[data-testid="stHeader"] {background: transparent}
.st-key-farmForm, .st-key-advicePanel {
  background: #fffefa;
  border-radius: 1rem !important;
  box-shadow: 0 1px 2px rgb(25 55 43 / 0.05), 0 10px 28px rgb(25 55 43 / 0.04);
}
.st-key-farmForm {padding: 1.35rem 1.4rem !important}
.st-key-advicePanel {padding: 1.35rem 1.4rem !important}
.topbar {display:flex; align-items:center; justify-content:space-between; gap:.75rem; margin-bottom:1rem; flex-wrap:wrap}
.brand {display:flex; align-items:center; gap:.65rem; font-weight:750; font-size:1.15rem; letter-spacing:-.025em; color:#19372b}
.brand-icon {background:linear-gradient(135deg,#1d4631,#347449); color:#f5f8e9; display:grid; place-items:center; width:2.15rem;
             height:2.15rem; border-radius:.65rem; font-size:1rem; box-shadow:0 2px 6px rgb(29 70 49 / 0.25)}
.status-pill {font-size:.78rem; font-weight:650; padding:.3rem .75rem; border-radius:999px; border:1px solid #cfe0c9;
              background:#edf5ea; color:#1f4a30; display:inline-flex; align-items:center; gap:.4rem}
.status-pill.offline {background:#f7f2e4; border-color:#e5d7b3; color:#6b5218}
.status-dot {width:.48rem; height:.48rem; border-radius:50%; background:#2e854d; display:inline-block}
.status-pill.offline .status-dot {background:#b7831b}
.hero {background:linear-gradient(112deg,#133728 38%,#24543c 78%,#2f6b4b); color:#f5f5e9; border-radius:1.25rem;
       padding:2.3rem 2.5rem; margin-bottom:1rem; position:relative; overflow:hidden;
       box-shadow:0 12px 30px rgb(19 55 40 / 0.14)}
.hero:after {content:""; position:absolute; right:-5rem; bottom:-14rem; width:35rem; height:35rem;
             border-radius:50%; transform:rotate(-20deg);
             background:repeating-radial-gradient(ellipse at center, transparent 0 17px,#dce5ae30 18px 19px,transparent 20px 26px);
             pointer-events:none}
.hero-content {position:relative; z-index:1; max-width:44rem}
.hero h1 {font-family:Georgia,serif; font-size:clamp(1.85rem,1.25rem + 2.8vw,3.45rem); font-weight:400;
          color:#fbf9e9; margin:0; padding:0; line-height:1.05; letter-spacing:-.045em}
.hero p {color:#e7f0dc; margin:.9rem 0 0; max-width:38rem; font-size:1.02rem; line-height:1.55}
.regions {margin-top:1.2rem; display:flex; flex-wrap:wrap; gap:.45rem}
.regions span {border:1px solid #e0ebc65e; background:rgb(23 60 42 / 0.72); color:#f2f4e6;
               border-radius:999px; font-size:.78rem; font-weight:550; padding:.3rem .75rem}
.onboarding {display:grid; gap:.75rem; margin-bottom:.65rem}
.onboarding-head {padding:1.05rem 1.15rem; background:#f2f5ea; border:1px solid #dce4d6; border-radius:.85rem; color:#1f3b2c}
.onboarding-head strong {display:block; margin-bottom:.25rem; font-size:1.03rem}
.onboarding-head p {margin:0; font-size:.93rem; line-height:1.45; color:#355243}
.guide-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:.6rem}
.guide-step {background:#fafaf4; border:1px solid #e2e8dc; border-radius:.75rem; padding:.75rem .85rem}
.guide-num {display:inline-grid; place-items:center; width:1.35rem; height:1.35rem; border-radius:999px;
            background:#347449; color:#fff; font-size:.74rem; font-weight:700; margin-bottom:.35rem}
.guide-step strong {display:block; font-size:.87rem; color:#19372b; margin-bottom:.15rem}
.guide-step span {display:block; font-size:.81rem; color:#496154; line-height:1.35}
.advice-header {display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.5rem; margin-bottom:.7rem}
.advice-label {background:#dff0dc; color:#1d4a2b; padding:.26rem .72rem; border-radius:999px;
               display:inline-block; font-size:.77rem; font-weight:700; letter-spacing:.01em}
.advice-label.live {background:#d9efe6; color:#114b37; border:1px solid #b5decb}
.model-chip {font-size:.75rem; color:#4b6255; background:#f1f3ea; padding:.22rem .6rem; border-radius:999px}
.advice-meta {font-size:1rem; font-weight:650; color:#19372b; margin:0 0 .75rem}
.advice-summary {background:#f3f7ee; border-left:4px solid #347449; border-radius:.55rem; padding:.85rem 1rem;
                 margin-bottom:.85rem; color:#1d3528; font-size:.96rem; line-height:1.55}
.step-list {display:grid; gap:.65rem; margin:.4rem 0 .9rem}
.step-card {background:#fcfcf8; border:1px solid #dfe7d9; border-radius:.85rem; padding:.85rem .95rem}
.step-head {display:flex; align-items:flex-start; gap:.65rem}
.step-num {flex:0 0 auto; width:1.6rem; height:1.6rem; border-radius:999px; background:#235737; color:#fbf9e9;
           display:grid; place-items:center; font-size:.82rem; font-weight:700; margin-top:.05rem}
.step-action {font-weight:650; color:#163325; font-size:.95rem; line-height:1.45}
.step-why {margin:.45rem 0 0 2.25rem; padding:.45rem .7rem; background:#f2f5ec; border-radius:.5rem;
           font-size:.87rem; color:#314d3e; line-height:1.45}
.step-why strong {color:#214b32}
.callout-card {border-radius:.75rem; padding:.75rem .9rem; margin-bottom:.65rem; font-size:.9rem; line-height:1.45}
.callout-card strong {display:block; margin-bottom:.2rem; font-size:.84rem; text-transform:uppercase; letter-spacing:.03em}
.callout-season {background:#eef5ec; border:1px solid #d5e4d1; color:#1e432d}
.callout-verify {background:#fbf6e8; border:1px solid #eadbb6; color:#574011}
@media (max-width:640px) {
  .block-container {padding:1.1rem .85rem 2rem}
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
            st.html(
                f'<div class="advice-header"><span class="{badge_class}">{badge}</span>{model_chip}</div>'
                f'<p class="advice-meta">{meta}</p>'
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
                f'<div class="callout-card callout-season"><strong>Season check</strong>{html.escape(advice["season_tip"])}</div>'
                if advice.get("season_tip")
                else ""
            )
            st.html(
                f'<div class="advice-summary">{html.escape(advice["summary"])}</div>'
                f'<div class="step-list">{steps_html}</div>'
                f'{season_html}'
                f'<div class="callout-card callout-verify"><strong>Check locally</strong>{html.escape(advice["verify"])}</div>'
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
