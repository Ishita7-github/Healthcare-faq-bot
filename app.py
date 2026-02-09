from flask import Flask, request, jsonify, render_template
import json
import requests
import os

app = Flask(__name__)

# ---------- LOAD LOCAL DATASET ----------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FAQ_PATH = os.path.join(BASE_DIR, "faqs.json")

with open(FAQ_PATH, "r", encoding="utf-8") as f:
    FAQS = json.load(f)

# ---------- INTENT DETECTION ----------

def detect_intent(q):
    q = q.lower()
    if "symptom" in q:
        return "symptoms"
    if "treat" in q or "medicine" in q or "cure" in q:
        return "treatment"
    if "advice" in q or "precaution" in q or "diet" in q:
        return "advice"
    return "general"

# ---------- DISEASE EXTRACTION ----------

def extract_disease(query):
    remove_words = [
        "symptoms", "symptom", "treatment", "treat",
        "medicine", "cure", "advice", "precaution", "diet",
        "of", "for", "about", "what", "is", "the"
    ]

    q = query.lower()
    for w in remove_words:
        q = q.replace(w, "")

    return q.strip()

# ---------- LOCAL DATA SEARCH ----------

def local_search(disease, intent):
    disease = disease.lower()

    if disease in FAQS:
        data = FAQS[disease]

        if intent == "general":
            return data

        if intent == "advice":
         return {
        "category": data.get("category", ""),
        "advice": data.get("advice") or data.get("health_advice") or data.get("precautions") or "Not available"
    }

    return {
    "category": data.get("category", ""),
    intent: data.get(intent, "Not available")
}


    return None

# ---------- PUBMED FALLBACK ----------

def pubmed_exists(disease):
    try:
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        params = {
            "db": "pubmed",
            "term": disease,
            "retmode": "json",
            "retmax": 1
        }
        r = requests.get(url, params=params, timeout=10)
        ids = r.json()["esearchresult"]["idlist"]
        return bool(ids)
    except:
        return False

# ---------- ROUTES ----------

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/search", methods=["GET", "POST"])
def search():
    if request.method == "POST":
        data = request.get_json()
        query = data.get("q", "").strip()
    else:
        query = request.args.get("q", "").strip()

    if not query:
        return jsonify({"error": "Empty query"}), 400

    intent = detect_intent(query)
    disease = extract_disease(query)

    # Step 1 → Local JSON Search
    result = local_search(disease, intent)

    if result:
        return jsonify({
            "source": "local_dataset",
            "disease": disease.capitalize(),
            "data": result
        })

    # Step 2 → PubMed fallback
    if pubmed_exists(disease):
        return jsonify({
            "source": "pubmed",
            "disease": disease.capitalize(),
            "data": {
                "category": "Medical Condition",
                "symptoms": "This condition is documented in medical literature. Consult a doctor.",
                "treatment": "Treatment depends on diagnosis and patient condition.",
                "advice": "Seek medical consultation for proper guidance."
            }
        })

    return jsonify({"error": "Disease not found in database."})

# ---------- RUN ----------

if __name__ == "__main__":
    app.run(debug=True, port=5000)
