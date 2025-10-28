import os, json, math
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from dotenv import load_dotenv

# Optional Mongo support
MONGO_OK = False
try:
    from pymongo import MongoClient
    MONGO_OK = True
except Exception:
    MONGO_OK = False

load_dotenv()

app = Flask(__name__)
CORS(app)

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "5000"))

# Load catalogs
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FOODS = load_json(os.path.join(BASE_DIR, "catalogs", "foods.json"))
ROUTINES = load_json(os.path.join(BASE_DIR, "catalogs", "routines.json"))
MEDS = load_json(os.path.join(BASE_DIR, "catalogs", "meds.json"))

# Optional Mongo
MONGO_URI = os.getenv("MONGO_URI")
db = None
if MONGO_URI and MONGO_OK:
    client = MongoClient(MONGO_URI)
    db = client.get_default_database()

def bmi(h_cm, w_kg):
    try:
        return w_kg / ((h_cm/100)**2)
    except Exception:
        return None

def normalize_0_1(x, lo, hi):
    if hi == lo: return 0.0
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))

@app.get("/api/ping")
def ping():
    return jsonify({"ok": True, "time": datetime.utcnow().isoformat()+"Z"})

@app.post("/api/recommendations/preview")
def recommendations_preview():
    """
    Input JSON:
    {
      "profile": {"age": 35, "sex": "F", "height_cm": 165, "weight_kg": 68,
                  "allergies": ["dairy_allergy"], "conditions": ["hypertension"],
                  "meds_current": ["metformin"]},
      "vitals": {"hr_bpm": 76, "sbp": 132, "dbp": 86, "glucose_mgdl": 130, "steps": 5600, "sleep_hours": 6.5},
      "lifestyle": {"calories": 2100, "carbs_g": 260, "protein_g": 90, "fat_g": 70, "water_ml": 1800, "exercise_min": 25, "stress_1_5": 3}
    }
    """
    data = request.get_json(force=True, silent=True) or {}
    profile = data.get("profile", {})
    vitals = data.get("vitals", {})
    lifestyle = data.get("lifestyle", {})
    # Basic features
    h = profile.get("height_cm", 170)
    w = profile.get("weight_kg", 70)
    bmi_val = bmi(h, w) or 24.0
    sbp = vitals.get("sbp", 120)
    dbp = vitals.get("dbp", 80)
    glucose = vitals.get("glucose_mgdl", 100)
    steps = vitals.get("steps", 4000)
    sleep = vitals.get("sleep_hours", 7)
    cals = lifestyle.get("calories", 2000)
    carbs = lifestyle.get("carbs_g", 250)
    protein = lifestyle.get("protein_g", 75)
    fat = lifestyle.get("fat_g", 70)
    water = lifestyle.get("water_ml", 1500)
    stress = lifestyle.get("stress_1_5", 3)
    conditions = set([c.lower() for c in profile.get("conditions", [])])
    allergies = set([a.lower() for a in profile.get("allergies", [])])

    # Content-based vector for user nutrition preference (aim: lower sodium if BP high, more fiber/protein if glucose high)
    sodium_target = 1.0 - normalize_0_1((sbp+dbp)/2.0, 70, 150)
    fiber_pref = normalize_0_1(glucose, 90, 180)  # higher glucose -> more fiber
    protein_pref = normalize_0_1(protein, 40, 150)
    calorie_target = 2000 if bmi_val < 25 else 1800

    user_vec = np.array([[calorie_target/2500.0, fiber_pref, protein_pref, sodium_target]])

    # Build item vectors for foods (calories normalized, crude fiber proxy from tags, protein, inverse sodium)
    def food_to_vec(f):
        cal = f["nutrition"]["calories"]/2500.0
        prot = f["nutrition"]["protein_g"]/150.0
        sod = f["nutrition"]["sodium_mg"]/2300.0
        fiber_tag = 1.0 if "high_fiber" in f.get("tags", []) or "whole_grain" in f.get("tags", []) else 0.2
        return np.array([cal, fiber_tag, prot, 1.0 - sod])

    def allowed_food(f):
        for ci in f.get("contraindications", []):
            if ci.lower() in allergies:
                return False
        if "hypertension" in conditions and f["nutrition"]["sodium_mg"] > 600:
            return False
        return True

    food_scores = []
    for f in FOODS:
        if not allowed_food(f):
            continue
        vec = food_to_vec(f).reshape(1, -1)
        score = float(cosine_similarity(user_vec, vec)[0][0])
        # Simple rule boosts
        if glucose >= 126 and ("high_fiber" in f.get("tags", []) or "whole_grain" in f.get("tags", [])):
            score += 0.1
        if "low_sodium" in f.get("tags", []) and (sbp >= 130 or dbp >= 80):
            score += 0.1
        food_scores.append((score, f))

    food_scores.sort(key=lambda x: x[0], reverse=True)
    top_foods = [{"id": f["item_id"], "title": f["name"],
                  "detail": f'{f["nutrition"]["calories"]} kcal, P{f["nutrition"]["protein_g"]} C{f["nutrition"]["carbs_g"]} F{f["nutrition"]["fat_g"]}, Na {f["nutrition"]["sodium_mg"]}mg',
                  "rationale": "Matched to fiber/protein/sodium targets.",
                  "score": round(s, 3)} for s, f in food_scores[:3]]

    # Routines: rule-based on BP, sleep, steps
    routine_list = []
    for r in ROUTINES:
        score = 0.5
        if (sbp >= 130 or dbp >= 80) and "cardio" in r["tags"]:
            score += 0.3
        if sleep < 7 and "sleep_support" in r["tags"]:
            score += 0.2
        if steps < 6000 and "low_impact" in r["tags"]:
            score += 0.1
        routine_list.append((score, r))
    routine_list.sort(key=lambda x: x[0], reverse=True)
    top_routines = [{"id": r["item_id"], "title": r["name"],
                     "detail": r.get("notes",""),
                     "rationale": "Selected from vitals & sleep trends.",
                     "score": round(s, 3)} for s, r in routine_list[:3]]

    # Med reminders only for user-declared meds
    declared = [m.lower() for m in profile.get("meds_current", [])]
    med_recs = []
    for m in MEDS:
        # Include if a declared med name appears in the catalog item name
        if any(d in m["name"].lower() for d in declared):
            med_recs.append({
                "id": m["item_id"],
                "title": m["name"],
                "detail": "Reminders at: " + ", ".join(m.get("reminder_times", [])),
                "rationale": "Per user-entered regimen.",
                "score": 0.9
            })

    result = {
        "date": datetime.utcnow().date().isoformat(),
        "diet": top_foods,
        "routine": top_routines,
        "med": med_recs,
        "disclaimer": "General wellness suggestions only; not medical advice. Consult a clinician for diagnosis/treatment."
    }

    # Optionally log to Mongo
    if db is not None:
        db.recs.insert_one({
            "created_at": datetime.utcnow(),
            "user_preview": {"profile": profile, "vitals": vitals, "lifestyle": lifestyle},
            "result": result
        })

    return jsonify(result)

if __name__ == "__main__":
    print(f"Starting API on {API_HOST}:{API_PORT} ...")
    app.run(host=API_HOST, port=API_PORT, debug=True)
