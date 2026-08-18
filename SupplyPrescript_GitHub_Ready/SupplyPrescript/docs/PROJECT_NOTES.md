# SupplyPrescript Project Notes

## Requirement mapping

| Source requirement | Implementation |
|---|---|
| XGBoost / LightGBM predictive model | `backend/app/services/predictor.py` |
| SciPy / PuLP prescriptive solver | `backend/app/services/optimizer.py` |
| Budget / time / capacity constraints | LP feasibility checks + scoring |
| FastAPI write-back | `/api/decisions/{shipment_id}/execute` |
| Operational React UI | `frontend/src/App.jsx` |
| Predictive baseline | XGBoost classifier |
| Three alternative actions | Air Freight / Secondary Supplier / Delay Launch |
| Optimization audit | Budget is checked for every candidate |
| Write-back check | API test + SQLAlchemy transaction |
| Closed-loop evaluation | `closed_loop.py` |
| Decision ROI | `/api/roi` + dashboard |
| Continuous learning | retraining endpoint and automatic threshold trigger |

## Demo

Select a shipment, analyze it, compare the three prescriptions, execute one, then evaluate the result. Use different actual-cost and actual-delay values to demonstrate the closed-loop ROI calculation.
