from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ShipmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product: str
    supplier: str
    origin: str
    destination: str
    quantity: int
    lead_time_days: float
    historical_delay_rate: float
    supplier_reliability: float
    inventory_days: float
    shipment_cost: float
    criticality: float
    predicted_probability: float | None
    predicted_delay_days: float | None
    status: str


class Recommendation(BaseModel):
    action: str
    rank: int
    predicted_cost: float
    predicted_delay_days: float
    predicted_score: float
    rationale: str


class AnalysisOut(BaseModel):
    shipment: ShipmentOut
    risk_probability: float
    predicted_delay_days: float
    recommendations: list[Recommendation]


class ExecuteDecisionIn(BaseModel):
    action: str
    actual_cost: float | None = Field(default=None, ge=0)
    actual_delay_days: float | None = Field(default=None, ge=0)


class DecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    shipment_id: int
    action: str
    rank: int
    predicted_cost: float
    predicted_delay_days: float
    predicted_score: float
    executed: bool
    actual_cost: float | None
    actual_delay_days: float | None
    outcome: str | None
    roi_score: float | None
    created_at: datetime
    executed_at: datetime | None


class ROIOut(BaseModel):
    total_decisions: int
    executed_decisions: int
    evaluated_decisions: int
    successful_decisions: int
    success_rate: float
    average_roi: float
    total_actual_cost: float
    total_predicted_cost: float
