import os
import base64
import requests
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)

EXTEND_API_KEY = "sk_bhmgAlWpo1qxk4C0HHQSu"
PROCESSOR_ID = "ex_4clEWTvdjNM5Fj6PFMn6r"
BASE_URL = "https://api.extend.ai"

HEADERS = {
    "Authorization": f"Bearer {EXTEND_API_KEY}",
    "x-extend-api-version": "2026-02-09",
    "Content-Type": "application/json",
}

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/extract", methods=["POST"])
def extract():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    # First upload the file to get a file URL, then run extraction
    # extend.ai accepts base64 encoded file content
    file_bytes = file.read()
    b64 = base64.b64encode(file_bytes).decode("utf-8")

    response = requests.post(
        f"{BASE_URL}/v1/extract",
        headers=HEADERS,
        json={
            "extractor": {"id": PROCESSOR_ID},
            "file": {
                "name": file.filename,
                "base64": b64,
            },
        },
    )

    if not response.ok:
        return jsonify({
            "error": f"extend.ai API error {response.status_code}",
            "details": response.text
        }), response.status_code

    data = response.json()
    output = data.get("output", {})
    value = output.get("value", {})

    # If county missing but postal code present, look it up via postcodes.io
    if not value.get("County") and value.get("postal_code"):
        postcode = value["postal_code"].replace(" ", "")
        pc_resp = requests.get(f"https://api.postcodes.io/postcodes/{postcode}", timeout=5)
        if pc_resp.ok:
            pc_data = pc_resp.json().get("result", {})
            county = pc_data.get("admin_county") or pc_data.get("admin_district")
            if county:
                value["County"] = county
                data["county_source"] = "postcodes.io"

    return jsonify(data)

if __name__ == "__main__":
    app.run(debug=True, port=5001)
