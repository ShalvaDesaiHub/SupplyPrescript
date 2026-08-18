from datetime import datetime
from pathlib import Path
import json
import os
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Decision, ModelRun, Shipment
from .schemas import (
    AnalysisOut,
    DecisionOut,
    ExecuteDecisionIn,
    ROIOut,
    ShipmentOut,
)
from .services.predictor import META_PATH, predict, train_model
from .services.optimizer import optimize_actions
from .services.closed_loop import evaluate_pending, retrain_and_record, should_retrain

app = FastAPI(
    title="SupplyPrescript API",
    version="1.0.0",
    description="Closed-loop prescriptive supply-chain analytics.",
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)


def seed_if_empty(db: Session):
    if db.query(Shipment).count() > 0:
        return

    csv_path = Path(__file__).resolve().parents[1] / "data" / "supply_chain.csv"
    if not csv_path.exists():
        from .services.predictor import train_model
        from subprocess import run
        run(["python", str(csv_path.parent / "generate_data.py")], check=True)

    df = pd.read_csv(csv_path)
    for _, row in df.head(80).iterrows():
        db.add(
            Shipment(
                id=int(row["shipment_id"]),
                product=row["product"],
                supplier=row["supplier"],
                origin=row["origin"],
                destination=row["destination"],
                quantity=int(row["quantity"]),
                lead_time_days=float(row["lead_time_days"]),
                historical_delay_rate=float(row["historical_delay_rate"]),
                supplier_reliability=float(row["supplier_reliability"]),
                inventory_days=float(row["inventory_days"]),
                shipment_cost=float(row["shipment_cost"]),
                criticality=float(row["criticality"]),
                status="pending",
            )
        )
    db.commit()


@app.on_event("startup")
def startup():
    db = next(get_db())
    try:
        seed_if_empty(db)
        if not META_PATH.exists():
            train_model()
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok", "service": "SupplyPrescript"}


@app.get("/api/shipments", response_model=list[ShipmentOut])
def shipments(db: Session = Depends(get_db)):
    seed_if_empty(db)
    return db.query(Shipment).order_by(Shipment.id).all()


@app.get("/api/shipments/{shipment_id}", response_model=ShipmentOut)
def shipment_detail(shipment_id: int, db: Session = Depends(get_db)):
    item = db.get(Shipment, shipment_id)
    if not item:
        raise HTTPException(404, "Shipment not found")
    return item


@app.post("/api/analyze/{shipment_id}", response_model=AnalysisOut)
def analyze(shipment_id: int, db: Session = Depends(get_db)):
    shipment = db.get(Shipment, shipment_id)
    if not shipment:
        raise HTTPException(404, "Shipment not found")

    features = {
        "lead_time_days": shipment.lead_time_days,
        "historical_delay_rate": shipment.historical_delay_rate,
        "supplier_reliability": shipment.supplier_reliability,
        "inventory_days": shipment.inventory_days,
        "shipment_cost": shipment.shipment_cost,
        "criticality": shipment.criticality,
        "quantity": shipment.quantity,
    }
    probability, delay = predict(features)
    shipment.predicted_probability = probability
    shipment.predicted_delay_days = delay
    shipment.status = "analyzed"

    recommendations = optimize_actions(shipment, delay)
    db.commit()
    db.refresh(shipment)

    return {
        "shipment": shipment,
        "risk_probability": probability,
        "predicted_delay_days": delay,
        "recommendations": recommendations,
    }


@app.post("/api/decisions/{shipment_id}/execute", response_model=DecisionOut)
def execute_decision(
    shipment_id: int,
    payload: ExecuteDecisionIn,
    db: Session = Depends(get_db),
):
    shipment = db.get(Shipment, shipment_id)
    if not shipment:
        raise HTTPException(404, "Shipment not found")

    if shipment.predicted_delay_days is None:
        raise HTTPException(400, "Analyze the shipment before executing a decision.")

    recommendations = optimize_actions(shipment, shipment.predicted_delay_days)
    selected = next(
        (r for r in recommendations if r["action"] == payload.action), None
    )
    if not selected:
        raise HTTPException(400, "Action is not a valid recommendation.")

    decision = Decision(
        shipment_id=shipment_id,
        action=selected["action"],
        rank=selected["rank"],
        predicted_cost=selected["predicted_cost"],
        predicted_delay_days=selected["predicted_delay_days"],
        predicted_score=selected["predicted_score"],
        executed=True,
        executed_at=datetime.utcnow(),
        actual_cost=payload.actual_cost,
        actual_delay_days=payload.actual_delay_days,
    )
    db.add(decision)
    shipment.status = "decision_executed"
    db.commit()
    db.refresh(decision)
    return decision


@app.get("/api/decisions", response_model=list[DecisionOut])
def decisions(db: Session = Depends(get_db)):
    return db.query(Decision).order_by(Decision.created_at.desc()).all()


@app.post("/api/evaluate")
def evaluate(db: Session = Depends(get_db)):
    evaluated = evaluate_pending(db)
    retrained = False
    metadata = None
    if should_retrain(db):
        metadata = retrain_and_record(db)
        retrained = True
    return {
        "evaluated_decisions": evaluated,
        "retrained": retrained,
        "model": metadata,
    }


@app.post("/api/retrain")
def retrain(db: Session = Depends(get_db)):
    metadata = retrain_and_record(db)
    return metadata


@app.get("/api/model-info")
def model_info():
    if not META_PATH.exists():
        return train_model()
    return json.loads(META_PATH.read_text())


@app.get("/api/roi", response_model=ROIOut)
def roi(db: Session = Depends(get_db)):
    all_decisions = db.query(Decision).all()
    executed = [d for d in all_decisions if d.executed]
    evaluated = [d for d in executed if d.roi_score is not None]
    successful = [d for d in evaluated if d.roi_score >= 0.5]

    return {
        "total_decisions": len(all_decisions),
        "executed_decisions": len(executed),
        "evaluated_decisions": len(evaluated),
        "successful_decisions": len(successful),
        "success_rate": round(len(successful) / len(evaluated) * 100, 2) if evaluated else 0.0,
        "average_roi": round(sum(d.roi_score for d in evaluated) / len(evaluated), 4) if evaluated else 0.0,
        "total_actual_cost": round(sum(d.actual_cost or 0 for d in evaluated), 2),
        "total_predicted_cost": round(sum(d.predicted_cost for d in evaluated), 2),
    }
