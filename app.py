"""AgroNova's Streamlit entry point."""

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
from pilot import record, save_feedback, totals
from settings import gemini_settings

st.set_page_config(page_title="AgroNova | Smart Farming Assistant", page_icon="🌱", layout="wide")

st.html("""
<style>
.block-container {max-width: 1150px; padding: 2.1rem 2.2rem 3.2rem}
header[data-testid="stHeader"] {background: transparent}
.st-key-farmForm, .st-key-advicePanel {background: #fffefa}
.st-key-farmForm {padding: 1.25rem !important}
.st-key-advicePanel {padding: 1.25rem !important}
.brand {display:flex; align-items:center; gap:.65rem; margin-bottom:1rem; font-weight:750;
        font-size:1.1rem; letter-spacing:-.025em}
.brand-icon {background:#234c36; color:#f5f8e9; display:grid; place-items:center; width:2.05rem;
             height:2.05rem; border-radius:.65rem; font-size:.95rem}
.hero {background:linear-gradient(106deg,#153b2b 44%,#275840); color:#f5f5e9; border-radius:1.25rem;
       padding:2.5rem 2.6rem; margin-bottom:.65rem; position:relative; overflow:hidden}
.hero:after {content:""; position:absolute; right:-5rem; bottom:-14rem; width:35rem; height:35rem;
             border-radius:50%; transform:rotate(-20deg);
             background:repeating-radial-gradient(ellipse at center, transparent 0 17px,#dce5ae35 18px 19px,transparent 20px 26px);
             pointer-events:none}
.hero-content {position:relative; z-index:1; max-width:43rem}
.hero h1 {font-family:Georgia,serif; font-size:clamp(2.1rem,5.2vw,4rem); font-weight:400;
          color:#fbf9e9; margin:0; padding:0; line-height:1.02; letter-spacing:-.055em}
.hero p {color:#edf3df; margin:1rem 0 0; max-width:35rem; font-size:1rem; line-height:1.5}
.regions {margin-top:1.25rem; display:flex; flex-wrap:wrap; gap:.45rem}
.regions span {border:1px solid #e0ebc66b; background:#173c2a; color:#f2f4e6;
               border-radius:2rem; font-size:.76rem; padding:.29rem .67rem}
.empty {padding:1.1rem; background:#f0f2e6; border-radius:.85rem; color:#253d30}
.empty p {margin:0}
.empty strong {display:block; margin-bottom:.35rem; font-size:1.03rem}
.advice-label {background:#e1eddd; color:#24492e; padding:.22rem .62rem; border-radius:2rem;
               display:inline-block; font-size:.78rem; font-weight:700}
.st-key-advicePanel [data-testid="stText"] {white-space:pre-wrap; overflow-wrap:anywhere;
                         font-family:inherit; line-height:1.45}
.st-key-advicePanel [data-testid="stText"] pre {white-space:pre-wrap; overflow-wrap:anywhere; font-family:inherit}
@media (max-width:640px) {
  .block-container {padding:1.35rem .9rem 2rem}
  .hero {padding:1.45rem; border-radius:1rem}
  .hero:after {opacity:.6; right:-17rem}
  .st-key-farmForm, .st-key-advicePanel {padding:.85rem !important}
}
</style>
<div class="brand"><span class="brand-icon" aria-hidden="true">✳</span>AgroNova</div>
<section class="hero">
  <div class="hero-content">
    <h1>Smart Farming Assistant</h1>
    <p>Ask about your crop and field conditions. Get practical next steps, the reason behind each one, and what to check locally.</p>
    <div class="regions" aria-label="Pilot countries"><span>India</span><span>Ghana</span><span>Canada</span></div>
  </div>
</section>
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

if "recent_answers" not in st.session_state:
    previous = st.session_state.get("answer")
    if previous:
        previous["id"] = uuid4().hex
        previous["rated"] = st.session_state.get("rated_answer") == st.session_state.get("answer_sequence")
    st.session_state.recent_answers = [previous] if previous else []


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


def show_previous(answer):
    st.session_state.pop("form_message", None)
    st.session_state.answer = answer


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
            <div class="empty">
              <strong>Start with your field details</strong>
              <p>Your summary, numbered actions and reasons will appear here.</p>
            </div>
            """)
            st.caption(LOCAL_CHECK)
        else:
            context = answer["context"]
            advice = answer["advice"]
            badge = "Source-checked sample" if answer["mode"] == "Sample" else "Gemini response"
            st.html(f'<span class="advice-label">{badge}</span>')
            st.text(f"{context['region']}, {context['country']} · {context['crop']}")
            if answer["model_version"]:
                st.caption(f"Model: {answer['model_version']}")
            with st.expander("Question answered"):
                st.text(context["question"])
            st.text(advice["summary"])
            for number, step in enumerate(advice["steps"], start=1):
                st.text(f"{number}. {step['action']}")
                st.text(f"Why it helps · {step['why']}")
            if advice.get("season_tip"):
                st.markdown("**Season check**")
                st.text(advice["season_tip"])
            st.markdown("**Check locally**")
            st.text(advice["verify"])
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
        st.dataframe(table, hide_index=True, width="stretch")
