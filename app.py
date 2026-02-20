
from flask import Flask, request, jsonify, render_template
import requests
import xml.etree.ElementTree as ET

app = Flask(__name__)

# -----------------------------
# Helper: Convert list → readable text
# -----------------------------
def list_to_text(items):
    if not items:
        return "Not available"
    return "; ".join(items[:3])


# -----------------------------
# Fetch PubMed Data (Humans Filtered)
# -----------------------------
def fetch_pubmed_data(query):

    disease = query.lower()

    # Clean phrases
    remove_words = ["symptoms of", "treatment of", "about"]
    for word in remove_words:
        disease = disease.replace(word, "").strip()

    search_query = f'("{disease}"[MeSH Terms] OR "{disease}"[Title/Abstract]) AND Humans[MeSH Terms]'

    # Step 1: Search
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    search_params = {
        "db": "pubmed",
        "term": search_query,
        "retmode": "json",
        "retmax": 5
    }

    search_res = requests.get(search_url, params=search_params)
    search_data = search_res.json()
    id_list = search_data.get("esearchresult", {}).get("idlist", [])

    if not id_list:
        return None

    # Step 2: Fetch abstracts
    fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    fetch_params = {
        "db": "pubmed",
        "id": ",".join(id_list),
        "retmode": "xml"
    }

    fetch_res = requests.get(fetch_url, params=fetch_params)
    root = ET.fromstring(fetch_res.text)

    symptoms = []
    treatment = []
    advice = []

    for abstract in root.findall(".//AbstractText"):
        text = abstract.text
        if not text:
            continue

        lower = text.lower()

        if any(k in lower for k in ["symptom", "clinical presentation", "manifestation"]):
            symptoms.append(text.strip())

        if any(k in lower for k in ["treatment", "therapy", "management"]):
            treatment.append(text.strip())

        if any(k in lower for k in ["prevention", "risk factor", "lifestyle"]):
            advice.append(text.strip())

    return {
        "symptoms": symptoms,
        "treatment": treatment,
        "advice": advice
    }


# -----------------------------
# Routes
# -----------------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/search")
def search():

    query = request.args.get("q")

    if not query:
        return jsonify({"error": "No query provided"})

    pubmed_data = fetch_pubmed_data(query)

    if not pubmed_data:
        return jsonify({"error": "No medical data found"})

    return jsonify({
        "disease": query.title(),
        "source": "PubMed (Humans Filtered)",
        "data": {
            "category": "Medical Condition",
            "symptoms": list_to_text(pubmed_data.get("symptoms")),
            "treatment": list_to_text(pubmed_data.get("treatment")),
            "health_advice": list_to_text(pubmed_data.get("advice"))
        }
    })


if __name__ == "__main__":
    app.run(debug=True)
