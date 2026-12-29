# 🌱 AgroNova: Smart Farming Assistant

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://fa-2-agronova-eetvv2kqt5alqykqfqpl6f.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3B82F6?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/release/python-3120/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Framework-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Gemini](https://img.shields.io/badge/Gemini-3.5_Flash--Lite-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite)
[![GitHub](https://img.shields.io/badge/GitHub-FA--2--AgroNova-22C55E?style=for-the-badge&logo=github&logoColor=white)](https://github.com/gaurav-bardia-160/FA-2-AgroNova)

> **🌐 Live Web Application:** [**Click Here to Launch AgroNova on Streamlit Cloud**]([https://fa-2-agronova-eetvv2kqt5alqykqfqpl6f.streamlit.app/](https://ibcp-ai-fa-2-agronova-gb-mk.streamlit.app/?sid=6ddf8d19010c463a))

---

## 📖 Project Overview

**AgroNova** is an interactive, generative-AI smart farming assistant built in **Python** using **Streamlit** and the **Google Gemini API** for **IBCP / WACP CRS Artificial Intelligence — Formative Assessment 2**. It collects a farmer's location, crop, growth stage, soil type, season, preferences, and field question, then returns a plain-language summary, numbered action steps paired with `"Why it helps"` reasoning, a seasonal check, and local extension verification links across **India**, **Ghana**, and **Canada**.

---

## 🎯 The Problem It Solves

1. **Unstructured, Hard-to-Act-On AI Replies:** Raw LLM outputs are often long essays mixed with Markdown, making them hard for busy farmers to scan in the field.
2. **Missing Reasoning & Local Context:** Generic farming tips ignore crop stage, soil type, rainfall timing, and low-input constraints—leaving users unsure *why* a step matters.
3. **Overconfident Diagnosis & Unsafe Recommendations:** Unconstrained prompts can state unverified diagnoses, exact chemical doses, or fixed schedules without advising local agricultural extension confirmation.
4. **Lack of Pilot Feedback & Monitoring:** Without structured ratings and usage counters, teams cannot measure response quality or API reliability across pilot regions.

**How AgroNova Solves This:**  
AgroNova enforces a strict JSON schema via Gemini Structured Outputs, pairs every action with a one-sentence reason, flags mismatched sample inputs before calling the API, and logs anonymous usage and 5-point quality checklist feedback in SQLite.

---

## 👥 Key Stakeholders & Target Audience

| Stakeholder Group | Role / Interest | How AgroNova Benefits Them |
| :--- | :--- | :--- |
| **🌾 Farmers in India, Ghana & Canada** | Primary End Users | Receives clear, step-by-step, resource-aware field guidance with plain-language reasoning, downloadable `.txt` advice, and direct national extension links. |
| **🧑‍🔬 Local Extension Officers** | Agricultural Advisors | Farmers arrive with structured observations and scouting checks rather than unverified treatment guesses (`LOCAL_CHECK` reminder on every answer). |
| **🤖 AgroNova AI Student Team** | Developers & Evaluators | Monitors pilot queries, API errors, response latency, thumbs ratings, and 5-item quality checklist scores in a built-in `pandas` dashboard. |

---

## ✨ Complete Feature Set

### 1. 🧭 Field Context Form & Input Guardrails
* Captures **Country** (`India`, `Ghana`, `Canada`), **District or province**, **Soil type**, **Crop**, **Crop stage**, **Month or season**, **Farming preferences** (`Rainfed / save water`, `Low-input / non-chemical first`, `Low budget`, `Certified organic`, `Small farm`), and a detailed **field question**.
* **Conflict Guardrail (`conflicting_example`):** Detects when a user loads a sample question, edits a field (such as crop or region), and forgets to update the question—preventing mismatched API calls.
* **Clear Question:** Resets the question and answer panel while keeping the other field selections intact.

### 2. 📋 Structured Gemini Advice & Reasoning (`farming.py`)
* Uses Gemini Structured Outputs (`responseMimeType: "application/json"`, `responseJsonSchema`) with `SYSTEM_PROMPT` (`context-structured-v3`) to return:
  * **Summary:** Concise situational overview tailored to the stated crop, stage, and locality.
  * **Numbered Actions + "Why it helps":** Ordered, practical next steps (`1–5`), each paired with its underlying reason.
  * **Season Check:** Conditional timing check when a month or season is provided.
  * **Check Locally + Extension Links:** Safety confirmation prompt and one-click links to the **ICAR Krishi Vigyan Kendra portal** (India), **Ghana Ministry of Food and Agriculture** (Ghana), or **Agriculture and Agri-Food Canada** (Canada).
* **Plain-Text Export:** Download any sample or live Gemini answer as `agronova-advice.txt`.

### 3. 🧪 Six Source-Checked Field Examples (`cases.json`)
* One-click sample buttons under **Field examples** let users test the UI immediately—even without an API key—using authored answers backed by government and FAO sources:
  * **India:** `IN-01` Bikaner Pearl Millet (*Late monsoon planting*), `IN-02` Anand Tomato (*Water-saving tomato irrigation*)
  * **Ghana:** `GH-01` Tamale Maize (*Scout maize for fall armyworm*), `GH-02` Juaboso Cocoa (*Cocoa pods turning dark after rain*)
  * **Canada:** `CA-01` Saskatoon Canola (*Flea beetle damage in canola*), `CA-02` Alliston Potato (*Potato leaf spots after wet weather*)

### 4. 🎛️ Sidebar Controls & Session History
* **Simple language toggle:** Switches between everyday terminology and concise agricultural terms.
* **Temperature (`0.0–2.0`) & Response length (`1–5` steps):** Lets users tune variability and step count on live Gemini requests.
* **Session history:** Keeps the last **12** answers accessible in the sidebar during the active browser session.

### 5. 📊 Feedback Checklist & Pilot Activity Dashboard (`pilot.py`)
* **Rate this advice:** Captures thumbs up/down, optional comment (`max_chars=500`), and the 5-item quality checklist (`Fits your location and crop`, `Explains why each step helps`, `Uses clear, simple language`, `Gives practical next steps`, `Feels safe and avoids guessing`).
* **Pilot activity table:** Aggregates Queries, Answers, Errors, Ratings, Thumbs up/down, Avg. seconds, and Checklist `/ 5` by country and mode using `pandas` and SQLite (`pilot.sqlite3`).

---

## 🔍 Model Validation & Optimization (FA-2)

* The brief specifies Gemini 1.5 and `google-generativeai`. AgroNova defaults to **[Gemini 3.5 Flash-Lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite)** via the [Gemini REST API](https://ai.google.dev/api/generate-content) (`requests`) because Gemini 1.5 is retired. Set `GEMINI_MODEL` to override the default.
* Running `validate.py` across all six cases (`12/12` calls `ok`) reduced average response time from **4.8 s** (baseline) to **2.6 s** (optimized) and eliminated baseline over-diagnosis, unverified cultivar/chemical suggestions, and missing reasoning.
* Full case-by-case scoring, before/after excerpts, and validation commands are documented in [evidence/validation.md](evidence/validation.md) (and [VALIDATION.md](VALIDATION.md)).

---

## 🎨 User Interface (UI) Design

* **Natural Agronomic Light Theme (`.streamlit/config.toml`):** Warm cream canvas (`#f8f7f1`), soft sage cards (`#eeefe6`), forest-green accents (`#347449`), and high-contrast deep pine text (`#19372b`).
* **Hero Banner & Two-Column Workspace:** Gradient forest-green hero (`#153b2b` → `#275840`) with pilot country pills (`India`, `Ghana`, `Canada`), paired with a side-by-side **Ask about your field** form and **Field advice** output card.
* **Responsive Mobile Layout:** CSS media queries (`@media (max-width:640px)`) adapt container padding, hero sizing, and form spacing cleanly for phone screens.

---

## 📸 App Screenshots

> Add your deployed desktop and mobile screenshots inside `evidence/` as `evidence/desktop.png` and `evidence/mobile.png` (without exposing API keys or secrets).

### Desktop View
![AgroNova Desktop View](evidence/desktop.png)
*Slot 1 — Desktop browser view showing the submitted field form and live Gemini advice.*

### Mobile View
![AgroNova Mobile View](evidence/mobile.png)
*Slot 2 — Mobile browser view showing responsive layout, source links, and feedback checklist.*

---

## 🛠️ Technologies Used

* **Language:** Python 3.12
* **Web Framework:** [Streamlit](https://streamlit.io/) (`>=1.51,<2`)
* **AI Model & API:** Google Gemini (`gemini-3.5-flash-lite`) via REST API (`requests>=2.32,<3`)
* **Data & Analytics:** `pandas>=2.2,<4` + SQLite (`sqlite3`)
* **Configuration:** `python-dotenv>=1.0,<2` (`.env` locally, `st.secrets` on Streamlit Cloud)

---

## 🚀 Run Locally & Deploy on Streamlit Cloud

### Run Locally (Windows PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Add your Google AI Studio GEMINI_API_KEY inside .env (never commit .env)
python -m streamlit run app.py
```

### Run Validation Comparison
```powershell
python validate.py --case IN-01
python validate.py --case IN-01 --temperature 0.3 --max-steps 4
python validate.py
```

### Deploy on Streamlit Community Cloud
1. Open [Streamlit Community Cloud](https://share.streamlit.io/), choose **Create app**, select `gaurav-bardia-160/FA-2-AgroNova` (`main`), and set the entry point to `app.py`.
2. Under **Advanced settings**, select **Python 3.12** and add your key in **Secrets** (never commit real keys to `.env.example` or GitHub):
   ```toml
   GEMINI_API_KEY = "replace-with-your-key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ```
3. Open the live public URL on both desktop and mobile browsers, test a live Gemini query and feedback submission, and save your screenshots in `evidence/desktop.png` and `evidence/mobile.png`.
