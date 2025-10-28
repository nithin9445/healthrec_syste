# Project 19 – Personalized Healthcare Recommendation System (MVP)

A plug-and-play demo that recommends **diet**, **routine**, and **med reminders** from lifestyle + vitals.
Tech: **Flask** (API), **Streamlit** (UI), **scikit-learn**, optional **MongoDB** (not required for this demo).

## Quick Start (no MongoDB needed)
1) Create venv & install deps
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
```
2) In one terminal, run the API:
```bash
python app.py
```
3) In another terminal, run the UI:
```bash
streamlit run streamlit_app.py
```
4) Open the Streamlit URL (typically http://localhost:8501).

> If you prefer MongoDB, set MONGO_URI in a `.env` file and the API will use it for storing logs (optional).

## What’s inside
- `app.py` – Flask API with `/api/recommendations/preview` (no auth) for fast testing.
- `streamlit_app.py` – Streamlit UI to input lifestyle + vitals and get recommendations.
- `catalogs/foods.json`, `catalogs/routines.json`, `catalogs/meds.json` – tiny reference catalogs.
- `.env.example` – sample environment file.
- `requirements.txt` – dependencies.

## Disclaimer
This is **not** medical advice and does not prescribe new medication. It only suggests general wellness ideas
and sets **reminders for user-declared meds**. Always consult a licensed clinician for medical decisions.
