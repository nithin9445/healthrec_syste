import requests, os, json
import streamlit as st

API_BASE = os.getenv("API_BASE", "http://localhost:5000")

st.set_page_config(page_title="Personalized Health Recs", page_icon="🩺", layout="centered")
st.title("🩺 Personalized Healthcare Recommendation System (MVP)")
st.caption("Demo • Not medical advice")

with st.form("input_form"):
    st.subheader("Profile")
    c1, c2, c3 = st.columns(3)
    age = c1.number_input("Age", 1, 110, 35)
    sex = c2.selectbox("Sex", ["M","F","X"])
    height_cm = c3.number_input("Height (cm)", 120, 220, 170)
    weight_kg = c1.number_input("Weight (kg)", 30, 200, 75)
    conditions = st.multiselect("Conditions", ["hypertension","diabetes","hyperlipidemia","asthma"])
    allergies = st.multiselect("Allergies", ["dairy_allergy","fish_allergy","lactose_intolerance","metformin_allergy","statin_allergy"])
    meds_current = st.multiselect("Current Meds (for reminders)", ["metformin","statin"])

    st.subheader("Vitals (recent)")
    c4, c5, c6 = st.columns(3)
    hr_bpm = c4.number_input("Heart rate (bpm)", 40, 200, 76)
    sbp = c5.number_input("Systolic BP", 80, 200, 132)
    dbp = c6.number_input("Diastolic BP", 40, 140, 86)
    glucose_mgdl = c4.number_input("Glucose (mg/dL)", 60, 400, 110)
    steps = c5.number_input("Steps (today)", 0, 30000, 5600)
    sleep_hours = c6.number_input("Sleep (hrs)", 0.0, 24.0, 6.5)

    st.subheader("Lifestyle (today)")
    c7, c8, c9 = st.columns(3)
    calories = c7.number_input("Calories (kcal)", 0, 5000, 2000)
    carbs_g = c8.number_input("Carbs (g)", 0, 1000, 250)
    protein_g = c9.number_input("Protein (g)", 0, 400, 80)
    fat_g = c7.number_input("Fat (g)", 0, 300, 70)
    water_ml = c8.number_input("Water (ml)", 0, 8000, 1500)
    exercise_min = c9.number_input("Exercise (min)", 0, 300, 25)
    stress_1_5 = st.slider("Stress (1–5)", 1, 5, 3)

    submitted = st.form_submit_button("Get Recommendations")

if submitted:
    payload = {
        "profile": {"age": age, "sex": sex, "height_cm": height_cm, "weight_kg": weight_kg,
                    "allergies": allergies, "conditions": conditions, "meds_current": meds_current},
        "vitals": {"hr_bpm": hr_bpm, "sbp": sbp, "dbp": dbp, "glucose_mgdl": glucose_mgdl, "steps": steps, "sleep_hours": sleep_hours},
        "lifestyle": {"calories": calories, "carbs_g": carbs_g, "protein_g": protein_g, "fat_g": fat_g, "water_ml": water_ml,
                      "exercise_min": exercise_min, "stress_1_5": stress_1_5}
    }
    try:
        r = requests.post(f"{API_BASE}/api/recommendations/preview", json=payload, timeout=20)
        if r.status_code == 200:
            data = r.json()
            st.success("Recommendations generated.")
            st.subheader("Diet")
            for item in data.get("diet", []):
                st.write(f"**{item['title']}** — {item['detail']}  \n_{item['rationale']}_  \nScore: {item['score']}")
            st.subheader("Routine")
            for item in data.get("routine", []):
                st.write(f"**{item['title']}** — {item['detail']}  \n_{item['rationale']}_  \nScore: {item['score']}")
            if data.get("med"):
                st.subheader("Med Reminders")
                for item in data.get("med", []):
                    st.write(f"**{item['title']}** — {item['detail']}  \n_{item['rationale']}_")
            st.caption(data.get("disclaimer", ""))
        else:
            st.error(f"API error {r.status_code}: {r.text}")
    except Exception as e:
        st.error(f"Request failed: {e}")

st.divider()
st.caption("Tip: Set API_BASE env var if your API isn't on localhost:5000")
