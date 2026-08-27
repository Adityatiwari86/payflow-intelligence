# PayFlow Intelligence

An AI-native **Commerce → Payment → Reconciliation → Investigation** platform.
PayFlow simulates mock payments, reconciles expected vs actual settlement amounts,
and uses an **AI financial investigation** agent to explain mismatches — or flag
them as `unresolved` for human review when no evidence explains the difference.

> All payments are **MOCK** (no real money moves). The database is local SQLite
> and is auto-created on first run.

---

## Features

- **Conversational commerce** — describe what you want (e.g. *"wireless headphones
  under 5000 for gaming"*) and the AI extracts structured intent (category, price
  band, attributes) with **no hardcoded defaults**.
- **Dynamic product ranking** — products are scored against the extracted intent and
  sorted by relevance.
- **Mock checkout & payment simulation** — fee / tax / refund records are created
  deterministically and a settlement is calculated.
- **Reconciliation** — expected vs actual settlement amounts with status breakdown
  (Reconciled / Explained / Investigation Required / Unresolved).
- **AI investigation** — for a mismatch the agent gathers Fee/Tax/Refund evidence and:
  - if the recalculated expected matches actual → **`explained`** (with evidence),
  - if nothing explains the gap → **`unresolved`** (low confidence, `human_review`).
- **AI safety** — the agent never fabricates evidence; explanations reference only
  real record `trace_id`s; confidence < 0.5 always recommends human review.

---

## Tech Stack

| Layer   | Stack |
|---------|-------|
| Frontend | React 18 + Vite + TailwindCSS, React Router |
| Backend  | FastAPI + SQLAlchemy (SQLite) |
| AI       | Rule-based intent extraction + evidence investigation service |

---

## Project Structure

```
pay/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routers (ai, commerce, finance, payments)
│   │   ├── services/     # intent_extraction, investigation, payment, reconciliation...
│   │   ├── db/           # SQLAlchemy session + models
│   │   ├── config.py     # settings (env-driven, sensible defaults)
│   │   └── main.py       # FastAPI app entry (CORS, routers)
│   ├── migrations/       # Alembic migrations
│   ├── requirements.txt
│   ├── seed_demo.py      # creates the explained + unresolved demo investigations
│   └── payflow.db        # local DB (auto-created, gitignored)
└── frontend/
    └── src/
        ├── pages/         # Home, Commerce, Reconciliation, Investigations, ...
        └── components/    # cart, checkout, finance, layout
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+ (for the frontend)

---

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# run (no --reload needed; schema + tables auto-create)
python -m uvicorn app.main:app --port 8000
```

Backend is now at `http://127.0.0.1:8000` (`/docs` for Swagger).

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Frontend is at `http://localhost:5173`. Vite proxies `/api` → `http://127.0.0.1:8000`.

---

## Demo: the AI investigation

1. Visit `http://localhost:5173`, enter a query like
   *"wireless headphones under 10000"* → Commerce shows ranked headphones.
2. Add the **4th headphone** (Noise Canceling Headphones, ₹8,500) to cart →
   Checkout → Pay (mock).
3. Open **Reconciliation** — click any `INVESTIGATION REQUIRED` row, or open
   **Investigations**.
4. Two seeded scenarios illustrate the contrast:
   - **Explained** — a refund of ₹1,500 explains a ₹1,500 over-settlement
     (confidence 1.0, evidence attached).
   - **Unresolved** — the 4th-headphone order settled ₹6,500 instead of ₹8,500
     with **no refund/fee record** → `unresolved`, confidence 0.3, `human_review`.

To (re)create these demo investigations at any time:

```bash
cd backend
python seed_demo.py
```

---

## Key API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/v1/ai/extract-intent` | `{query}` → structured intent |
| GET  | `/api/v1/commerce/products` | product catalog |
| POST | `/api/v1/simulate` | simulate a mock payment (fee/tax/refund/settlement) |
| GET  | `/api/v1/finance/settlements` | reconciliation list |
| POST | `/api/v1/finance/investigations` | run AI investigation for a settlement |
| GET  | `/api/v1/finance/investigations` | list investigations |

---

## Notes

- **No secrets** — `OPENAI_API_KEY` is empty by default; intent extraction is
  rule-based. `SECRET_KEY` in `config.py` is a placeholder; set a real one via
  `.env` for any non-local use.
- **Database path** is resolved as an absolute path derived from the backend
  package location, so the repo is portable (clone anywhere).
- **`payflow.db` is gitignored** — a fresh clone starts empty; the app creates the
  schema on startup and you can run `seed_demo.py` for the demo data.

---

## Deployment (single service)

The backend **also serves the built frontend**, so the whole app deploys as one
service — no separate frontend host, proxy, or CORS configuration needed. The
frontend talks to the API via the same origin (`/api/...`).

### Deploy to Render (free)

1. Push this repo to GitHub.
2. In Render → **New** → **Blueprint** → connect the repo. Render reads
   `render.yaml` automatically.
3. Done. Render runs `npm run build` for the frontend, then
   `seed_demo.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

The app is live at the Render URL. Open it, enter a query, and explore
Reconciliation / Investigations.

> **Ephemeral DB:** Render's free filesystem is reset on each deploy/restart, so
> `seed_demo.py` re-creates the demo investigations on every start. For a
> persistent database, point `DATABASE_URL` at PostgreSQL (settings already exist
> in `app/config.py`) and switch the session engine accordingly.

### Alternative: separate frontend host

If you prefer a static host (Netlify / Vercel / Cloudflare Pages):
- Build: `cd frontend && npm run build` (output `dist/`).
- Set the host's rewrite so `/api/*` proxies to your backend URL, **or** set
  `VITE_API_URL` and have the frontend call `${import.meta.env.VITE_API_URL}/api/...`.
- Deploy the backend to any Python host (Railway, Fly.io, Koyeb, Hugging Face
  Spaces) with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

### Deploy to Hugging Face Spaces (Docker, free — no credit card)

This is the easiest fully-free option (Render/Railway/Koyeb now require a card
even on their free tier). A `Dockerfile` is included.

1. Create a free Hugging Face account at <https://huggingface.co/join> (no card).
2. **New Space** → name it → **SDK: Docker** → **Create**.
3. In the Space, either:
   - **Import from GitHub** (if offered) and point it at this repo, **or**
   - open the Space's `Dockerfile` in the web editor and paste the one from this
     repo (root `Dockerfile`), then commit.
4. HF builds the image and runs it. The app is live at
   `https://<user>-<space>.hf.space` — API and SPA are served from the same
   origin, so no extra config is needed.

> Free Spaces sleep after inactivity; the first load may take a few seconds.
