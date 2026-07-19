"""
Benail Meta Check — standalone webpage backed by a tiny Flask server.

The browser never sees XAI_API_KEY. It only talks to this server's
/api/suggest endpoint; this server is the only thing that talks to
api.x.ai. Nothing here ever writes to PrestaShop — it only reads
what you paste into the form and returns a suggestion.

Run locally:
    pip install -r requirements.txt
    export XAI_API_KEY="your-key-here"
    python server.py
    # open http://localhost:5000

Deploy anywhere that lets you set an environment variable and run a
Python process (Render, Railway, Fly.io, a VPS, etc.) — just set
XAI_API_KEY in that platform's secrets/env settings, never in code.
"""
import os
import json
import re

import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

XAI_API_KEY = os.environ.get("XAI_API_KEY")
XAI_ENDPOINT = "https://api.x.ai/v1/chat/completions"
XAI_MODEL = os.environ.get("XAI_MODEL", "grok-4")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/suggest", methods=["POST"])
def suggest():
    if not XAI_API_KEY:
        return jsonify({"error": "XAI_API_KEY is not set on the server. Set it as an environment variable and restart."}), 500

    data = request.get_json(force=True) or {}
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip()
    description = (data.get("description") or "").strip()
    attributes = (data.get("attributes") or "").strip()
    current_title = (data.get("title") or "").strip()
    current_desc = (data.get("desc") or "").strip()

    prompt = f"""You are an SEO metadata writer and fact-checker for benail.it, a B2B site selling professional nail-care products (gel, acrygel, semipermanente, tools) to nail technicians and beauty centers.

Write ONE improved meta_title and meta_description for this product, using ONLY facts present in the data below. Never invent certifications, percentages, durations, or safety claims not explicitly present in the description/attributes.

Product name: {name or '(not provided)'}
Category: {category or '(not provided)'}
Description (source of truth): {description or '(not provided)'}
Attributes/specs: {attributes or '(not provided)'}
Current meta title: {current_title or '(none)'}
Current meta description: {current_desc or '(none)'}

Requirements:
- meta_title: 50-60 characters, includes the product name and one distinguishing detail, not generic boilerplate.
- meta_description: 140-160 characters, natural sentence(s), states what the product is and who it's for, includes at most one claim keyword and only if it appears in the source data above.
- Do not repeat the exact current meta title/description if they are generic.
- List which claim keywords you used and confirm each is traceable to the source data.
- Report any remaining issues (e.g. if the source data is too thin to write a strong title, say so).

Respond ONLY with a raw JSON object, no markdown fences, no preamble, in this exact shape:
{{"meta_title": "...", "meta_description": "...", "claims_used": ["..."], "notes": "..."}}"""

    try:
        resp = requests.post(
            XAI_ENDPOINT,
            headers={
                "Authorization": f"Bearer {XAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": XAI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
                "max_tokens": 600,
            },
            timeout=30,
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        # strip stray markdown fences if the model adds them anyway
        raw = re.sub(r"^```json\s*|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        parsed = json.loads(raw)
        return jsonify(parsed)
    except requests.HTTPError as exc:
        return jsonify({"error": f"Grok API error: {exc} — {resp.text[:300]}"}), 502
    except (KeyError, json.JSONDecodeError) as exc:
        return jsonify({"error": f"Couldn't parse Grok's response: {exc}"}), 502
    except requests.RequestException as exc:
        return jsonify({"error": f"Request to Grok failed: {exc}"}), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
