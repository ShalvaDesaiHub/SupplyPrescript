# SupplyPrescript — Closed-Loop Prescriptive Analytics

SupplyPrescript is a runnable portfolio implementation of the **Closed-Loop Prescriptive Analytics** project described in the Axlero Solutions Advanced Data Analytics document.

It moves from:

> **What will happen? → What should we do? → Did it work? → Learn from the outcome**

The implementation includes:

- XGBoost-based shipment-delay prediction
- SciPy linear optimization for three feasible action alternatives
- FastAPI write-back API
- SQLite for zero-configuration local development
- React/Vite operational dashboard
- Decision execution and transactional write-back
- Decision ROI / outcome evaluation
- Automatic retraining trigger when enough evaluated outcomes accumulate
- Synthetic supply-chain data generator
- API tests
- Docker support

The project follows the source requirements on pages 5–7: predictive model, prescriptive solver, write-back architecture, operational UI, optimization audit, write-back check, closed-loop evaluation, decision ROI, and continuous-learning workflow. fileciteturn0file0

## Architecture

```text
                         ┌─────────────────────────┐
                         │ Synthetic Supply Data   │
                         │ suppliers / shipments   │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │ XGBoost Predictor       │
                         │ delay probability      │
                         │ predicted delay days   │
                         └────────────┬────────────┘
                                      │
                                      ▼
                         ┌─────────────────────────┐
                         │ SciPy Prescriptive      │
                         │ Optimization Engine     │
                         │ budget / capacity /     │
                         │ time constraints        │
                         └────────────┬────────────┘
                                      │
                                      ▼
┌───────────────────┐       ┌─────────────────────────┐
│ React Dashboard   │◄─────►│ FastAPI Application     │
│ recommendations   │       │ prediction + solver     │
│ execute decision  │       │ write-back + evaluation │
│ ROI / outcomes    │       └────────────┬────────────┘
└───────────────────┘                    │
                                         ▼
                              ┌─────────────────────┐
                              │ SQLite operational  │
                              │ database            │
                              └──────────┬──────────┘
                                         │
                                         ▼
                              ┌─────────────────────┐
                              │ Closed-loop engine  │
                              │ evaluate actual vs  │
                              │ predicted outcomes  │
                              └──────────┬──────────┘
                                         │
                                         ▼
                              ┌─────────────────────┐
                              │ Retrain XGBoost     │
                              │ when threshold met  │
                              └─────────────────────┘
```

## Project structure

```text
SupplyPrescript/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── services/
│   │       ├── predictor.py
│   │       ├── optimizer.py
│   │       └── closed_loop.py
│   ├── data/
│   │   ├── generate_data.py
│   │   └── supply_chain.csv
│   ├── models/
│   │   └── README.md
│   ├── tests/
│   │   └── test_api.py
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 1. Backend setup

Python 3.10+ is recommended.

```bash
cd backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Generate the synthetic dataset and train the baseline model:

```bash
python data/generate_data.py
python -m app.services.predictor
```

Start FastAPI:

```bash
uvicorn app.main:app --reload --port 8000
```

API documentation:

```text
http://localhost:8000/docs
```

Health check:

```text
http://localhost:8000/health
```

## 2. Frontend setup

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown by the terminal, normally:

```text
http://localhost:5173
```

The frontend expects the backend at:

```text
http://localhost:8000
```

You can change it with:

```bash
VITE_API_URL=http://localhost:8000
```

## 3. Docker

From the project root:

```bash
docker compose up --build
```

Backend:

```text
http://localhost:8000
```

Frontend:

```text
http://localhost:5173
```

## 4. Main workflow

1. Select a shipment.
2. Click **Analyze Risk**.
3. The XGBoost model predicts disruption probability and expected delay.
4. The SciPy optimizer generates three feasible alternatives.
5. Compare cost vs. speed trade-offs.
6. Click **Execute Decision**.
7. FastAPI writes the operational decision to SQLite.
8. Later, click **Evaluate Outcomes** to compare predicted and actual outcomes.
9. The dashboard shows decision ROI.
10. When enough evaluated outcomes exist, the closed-loop service can retrain the predictive model.

## 5. Optimization model

The solver treats each response as an action with:

- cost
- expected delay
- available capacity
- minimum inventory requirements

The optimization is implemented as a bounded linear-programming problem with SciPy. Hard budget constraints are checked after solving so that an infeasible recommendation cannot be returned.

The three action categories are intentionally aligned with the source scenario:

- Air Freight
- Secondary Supplier
- Delay Launch

The exact dollar values are configurable synthetic-data assumptions for a runnable portfolio implementation; the source document's example uses $15k air freight, a 10% secondary-supplier premium, and a launch-delay alternative. fileciteturn0file0

## 6. Closed-loop evaluation

The database stores:

- recommendation
- selected decision
- predicted cost
- predicted delay
- actual cost
- actual delay
- business outcome
- ROI score

The evaluator calculates whether the executed action performed better or worse than its prediction. If sufficient new outcomes are available, the model can be retrained.

## 7. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/api/shipments` | List shipments |
| GET | `/api/shipments/{id}` | Shipment detail |
| POST | `/api/analyze/{id}` | Predict risk + optimize actions |
| POST | `/api/decisions/{id}/execute` | Write selected decision |
| GET | `/api/decisions` | Decision history |
| POST | `/api/evaluate` | Evaluate pending outcomes |
| GET | `/api/roi` | ROI dashboard metrics |
| POST | `/api/retrain` | Retrain model |
| GET | `/api/model-info` | Model metadata |

## 8. GitHub

```bash
git init
git add .
git commit -m "feat: build SupplyPrescript closed-loop analytics platform"
git branch -M main
git remote add origin https://github.com/<your-username>/supply-prescript.git
git push -u origin main
```

Do not commit secrets, virtual environments, model binaries, or database files.

## Portfolio talking points

- Predictive analytics does not stop at forecasting.
- Optimization converts risk into constrained business actions.
- Write-back turns a dashboard into an operational application.
- Outcome evaluation creates the feedback loop.
- Decision ROI makes the impact measurable.
- Model retraining closes the learning cycle.

## Scope note

The source specification names PostgreSQL/Snowflake, FastAPI, Retool/React, XGBoost, and SciPy. This repository uses **SQLite locally** so the project runs without a cloud account or database server, while keeping FastAPI and the data-access layer replaceable for PostgreSQL/Snowflake deployment. fileciteturn0file0
