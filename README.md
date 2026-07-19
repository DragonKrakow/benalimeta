# Benail Meta Check

One page: paste a product's name/category/description/attributes/current
meta title/description, get an instant rule-based audit (length, generic
boilerplate, duplicate title/description, unverified claims), and
optionally a Grok-drafted alternative — all read-only, nothing is ever
pushed to PrestaShop.

## Why a backend at all?

The Grok API key can't safely live in the page's JavaScript — anyone
who views the page source in a public repo could copy it and run up
your bill. This tiny Flask server holds the key as an environment
variable and is the only thing that talks to `api.x.ai`; the browser
only ever talks to this server.

## Run it locally

```bash
cd benail-meta-check
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your real XAI_API_KEY
python server.py
```

Open http://localhost:5000

## Deploy it as a real standalone webpage

Any host that runs a small Python process and lets you set environment
variables works — e.g. Render, Railway, Fly.io, or a small VPS. Steps
are the same everywhere:

1. Push this folder to your repo (the `.env` file itself is gitignored
   — only `.env.example` gets committed).
2. On the hosting platform, set the environment variable
   `XAI_API_KEY` (and optionally `XAI_MODEL`, default `grok-4`) in
   its secrets/environment settings — never in code.
3. Set the start command to:
   ```
   gunicorn server:app
   ```
4. Deploy. The platform will give you a public URL for the page.

## What it does NOT do

- Does not connect to PrestaShop in any way.
- Does not write, save, or publish anything anywhere — the "suggest"
  step only returns text for you to read and copy.
- The rule-based audit (step 1) makes no network call at all; only
  the optional "Draft an alternative with Grok" button does.
