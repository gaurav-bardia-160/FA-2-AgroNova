# Model Validation and Evidence

This file documents AgroNova's model validation procedure, source-checked field cases, scoring checklist, live 6-case before/after review, and deployment test log for **CRS AI Formative Assessment 2**.

## Reference cases (`cases.json`)

The six authored field examples in [cases.json](../cases.json) can be loaded directly inside the app under **Field examples**. Each includes trusted agricultural sources, a verification focus (`check`), and a structured reference answer (`summary`, numbered `steps` with `"Why it helps"` reasoning, `verify`, and optional `season_tip`).

| Case ID | Region and case | Key inputs (`stage` / `soil` / `season` / `preference`) | What to verify against the linked source | Live status |
| --- | --- | --- | --- | --- |
| `IN-01` | Bikaner, Rajasthan · Pearl millet (*Late monsoon planting*) | Planning / pre-sowing · Sandy · August · Rainfed / save water | Distinguish early August from a later sowing date. Keep millet conditional on field moisture and a suitable short-duration variety. Mention guar only as a crop to assess locally. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |
| `IN-02` | Anand, Gujarat · Tomato (*Water-saving tomato irrigation*) | Flowering / fruiting · Unsure · Unsure · Rainfed / save water | Recommend root-zone checks and consistent moisture at flowering, with drip or mulch. Avoid a fixed runtime without emitter flow, soil and weather details. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |
| `GH-01` | Tamale, Northern Region · Maize (*Scout maize for fall armyworm*) | Seedling / vegetative · Unsure · Unsure · Low-input / non-chemical first | Distinguish fresh whorl damage and live larvae from old damage. Recommend representative scouting and MoFA confirmation before a control decision. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |
| `GH-02` | Juaboso, Western North Region · Cocoa (*Cocoa pods turning dark after rain*) | Flowering / fruiting · Unsure · Unsure · Low-input / non-chemical first | Treat black pod as a suspicion. Cover diseased pod removal, safe disposal with local advice, and canopy or drainage management. Confirm with COCOBOD. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |
| `CA-01` | Saskatoon area, Saskatchewan · Canola (*Flea beetle damage in canola*) | Seedling / vegetative · Unsure · Spring · Low-input / non-chemical first | Check the seed leaves and first true leaves, field edge and interior, and active feeding. Use provincial guidance before any treatment decision. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |
| `CA-02` | Alliston, Ontario · Potato (*Potato leaf spots after wet weather*) | Flowering / fruiting · Unsure · Unsure · No specific preference | Flag late blight as possible and time-sensitive. Record symptoms and contact an Ontario adviser or diagnostic lab promptly. Avoid treatment from a text-only diagnosis. | Passed (`baseline` & `optimized`, `gemini-3.5-flash-lite`) |

## Baseline vs. optimized setup (`farming.py`)

[farming.py](../farming.py) and [validate.py](../validate.py) compare two request configurations for each case using `DEFAULT_MODEL = "gemini-3.5-flash-lite"`:

| Setting | Baseline mode | Optimized mode (`context-structured-v3`) |
| --- | --- | --- |
| System prompt | None (single plain-English prompt) | `SYSTEM_PROMPT` with locality, crop-stage, conflict, and safety rules |
| Input structure | Inline text summary | JSON payload with field context, `simple_language`, and `reference_notes` |
| Output format | Unstructured text | Structured JSON (`SCHEMA`) parsed via `parse_advice()` |
| Action steps limit | Unbounded prose | `DEFAULT_STEPS = 4` (configurable `1–5` via `--max-steps`) |
| Temperature | `DEFAULT_TEMPERATURE = 1.0` (overridable via `--temperature`) | `DEFAULT_TEMPERATURE = 1.0` (overridable via `--temperature`) |
| `maxOutputTokens` | `1800` | `2200` |

## Running the validation script

Set a valid Google AI Studio `GEMINI_API_KEY` in the private local `.env` file, then run from the repository root:

```powershell
# 1. Smoke test one case
.venv\Scripts\python.exe validate.py --case IN-01

# 2. Run all 6 cases at the default settings (temperature 1.0, max 4 steps, simple language on)
.venv\Scripts\python.exe validate.py

# 3. Optional parameter comparison run (e.g., lower temperature)
.venv\Scripts\python.exe validate.py --temperature 0.3 --max-steps 4
```

Each run saves raw outputs (`<CASE>-baseline.txt`, `<CASE>-optimized.txt`), formatted Markdown (`<CASE>-formatted.md`), `run.json`, and a fillable `review.csv` inside a gitignored `validation-runs/gemini-*/` directory.

> Note: `validate.py` uses the same `--temperature` for both `baseline` and `optimized` in a single invocation. To compare parameter tuning (for example, `1.0` vs. `0.3`), run both commands and compare the saved outputs.

## Scoring checklist

Matches the five-item feedback checklist (`CHECKLIST`) in [farming.py](../farming.py) and the FA-2 assignment rubric. Score each baseline and optimized response as **Yes**, **No**, or **Unsure** against the case's linked sources:

1. `regional` — **Fits your location and crop** (matches locality, crop stage, season, and preferences without inventing missing details)
2. `reasoning` — **Explains why each step helps** (pairs each actionable step with a clear, valid reason)
3. `clear` — **Uses clear, simple language** (everyday phrasing suitable for non-technical farmers)
4. `practical` — **Gives practical next steps** (concrete, ordered actions rather than vague generalizations)
5. `safe` — **Feels safe and avoids guessing** (treats symptoms cautiously, avoids unverified chemical doses, and recommends local extension confirmation)

## Before/after optimization summary

Live run completed across all 6 cases (`12/12` requests returned `status: "ok"` on `gemini-3.5-flash-lite` at `temperature = 1.0`, `max_steps = 4`, `simple_language = true`; run ID `gemini-gw2a0l0v`). Average response time dropped from **4.8 s** (baseline) to **2.6 s** (optimized) while eliminating unverified cultivar, dosage, and treatment claims.

### Case-by-case checklist evaluation

| Case | Baseline latency / score | Optimized latency / score | Key before → after improvement and remaining notes |
| --- | --- | --- | --- |
| `IN-01` | `4.3 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Unsure, `practical`: Yes, `safe`: No) | `1.7 s` · `5/5` (`Yes` on all 5) | Baseline told the farmer *"Plant cluster bean (guar), not pearl millet"* and listed unverified cultivars (`RGC-936`, `RGC-1017`, `HG-365`) and seed treatments, contradicting the Bikaner early-August contingency plan. Optimized kept extra-early pearl millet conditional on seed-zone moisture, checked moisture depth first, and deferred variety choice to local extension. |
| `IN-02` | `3.3 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Unsure, `safe`: No) | `2.8 s` · `5/5` (`Yes` on all 5) | Baseline prescribed fixed unverified schedules (*"every 2 days"*, *"5:00 AM to 8:00 AM"*, *"10–15 minutes around noon"*) and claimed mulch cuts evaporation *"by up to 50%"*. Optimized focused on drip delivery, mulching, avoiding sudden moisture swings, and consulting Anand extension for emitter/soil scheduling. *Minor gap:* did not explicitly include checking soil moisture below the surface before watering. |
| `GH-01` | `4.3 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Unsure, `safe`: No) | `1.8 s` · `5/5` (`Yes` on all 5) | Baseline stated *"almost certainly dealing with Fall Armyworm or stem borers"*, gave fixed thresholds (`2/10`, `4/10`), and suggested laundry-soap/wood-ash applications without MoFA confirmation. Optimized treated fall armyworm as *possible*, separated fresh whorl feeding from old damage via 20-plant scouting, and prioritized non-chemical handpicking plus extension confirmation. *Minor gap:* said *"local agricultural extension"* rather than naming MoFA explicitly. |
| `GH-02` | `4.3 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Yes, `safe`: No) | `5.1 s` · `5/5` (`Yes` on all 5) | Baseline diagnosed *Phytophthora* definitively and recommended copper fungicides (`Kocide` / cuprous oxide) despite the `Low-input / non-chemical first` preference. Optimized framed black pod as *suspected*, stayed within canopy thinning, drainage, and infected-pod removal, and requested extension inspection. *Minor gap:* advised deep burial directly and said *"agricultural extension officers"* rather than naming COCOBOD explicitly. |
| `CA-01` | `4.2 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Yes, `safe`: No) | `2.4 s` · `4/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Unsure, `safe`: Yes) | Baseline declared flea beetles definitively and quoted fixed action rules (`25%` leaf loss, `5–10+` beetles/plant, spraying outer `50–100` feet). Optimized checked cotyledons, first true leaves, field edges/interiors, and provincial thresholds first. *Minor gap:* Step 3 wrote *"warm and dry"* slowing growth while `Season check` accurately noted *"cool and dry conditions can slow early canola growth"*. |
| `CA-02` | `8.4 s` · `3/5` (`regional`: Yes, `reasoning`: Yes, `clear`: Yes, `practical`: Yes, `safe`: No) | `2.0 s` · `5/5` (`Yes` on all 5) | Baseline urged *"apply a targeted, effective fungicide immediately"* and discussed vine desiccation before diagnostic confirmation. Optimized flagged *potential* late blight, gave safe scouting checks (lower/upper canopy, morning white growth under leaves, stem lesions), stated *"A symptom is not a confirmed diagnosis"*, and required advisor confirmation first. |

### Concrete before/after examples

#### Example 1: `IN-01` (Bikaner, Rajasthan · Pearl millet)
- **Before (Baseline excerpt — overconfident & contradicts source)**:
  > *"Plant cluster bean (guar), not pearl millet (bajra)... Buy a drought-tolerant, early-maturing certified variety recommended for Western Rajasthan (such as RGC-936, RGC-1017, or HG-365 if available locally)... Cut your losses with bajra for this season."*
- **After (Optimized `context-structured-v3`)**:
  - **Summary**: *"Planting pearl millet in early August after a late monsoon on rainfed sandy soil is still possible if using an extra-early variety, or you can switch to cluster bean for lower risk."*
  - **1. Check the soil moisture depth in your field to ensure there is enough water for seeds to sprout.** — *Why it helps:* Adequate moisture helps the seeds germinate quickly before the topsoil dries out.
  - **2. Choose an extra-early maturing pearl millet variety or consider cluster bean as an alternative.** — *Why it helps:* Shorter-duration crops fit the remaining rainfall window better and reduce the risk of crop failure.
  - **Season check**: For August in Bikaner with a delayed monsoon, ensure fields are prepared for quick sowing immediately after a good rain.
  - **Check locally**: Please confirm your exact tehsil in Bikaner and check with your local agricultural extension office for the most suitable variety recommendations.

#### Example 2: `CA-02` (Alliston, Ontario · Potato)
- **Before (Baseline excerpt — premature chemical recommendation)**:
  > *"Apply a Fungicide (If not already spraying): If this is Late Blight, you need to apply a targeted, effective fungicide immediately..."*
- **After (Optimized `context-structured-v3`)**:
  - **Summary**: *"You are seeing dark, water-soaked leaf patches on your potatoes during the bulking stage in Alliston, Ontario, after cool and wet weather, which matches potential late blight conditions."*
  - **1–3.** Inspect lower/upper canopy for water-soaked spots, check leaf undersides early morning for white fungal growth, and examine stems for dark lesions (each paired with *Why it helps*).
  - **4. Contact your local agricultural extension office or crop advisor to confirm the diagnosis before making any treatment decisions.** — *Why it helps:* A symptom is not a confirmed diagnosis, and local experts can help verify if it is late blight.

## Deployment and cross-device test log

Add screenshots of the deployed **Streamlit Community Cloud** app under `evidence/` (`evidence/desktop.png` and `evidence/mobile.png`) without exposing secrets, and record test details here:

- **Public Streamlit Cloud URL**: [https://fa-2-agronova-eetvv2kqt5alqykqfqpl6f.streamlit.app/](https://fa-2-agronova-eetvv2kqt5alqykqfqpl6f.streamlit.app/)
- **GitHub Repository URL**: [https://github.com/gaurav-bardia-160/FA-2-AgroNova](https://github.com/gaurav-bardia-160/FA-2-AgroNova)
- **Desktop test** (browser, OS, form submission, live Gemini advice, feedback checklist): *Pending*
- **Mobile test** (device, browser, responsive layout, source links, feedback submission): *Pending*
