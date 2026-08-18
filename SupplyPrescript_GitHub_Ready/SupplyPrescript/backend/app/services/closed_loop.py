from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session
from ..models import Decision, ModelRun
from .predictor import train_model


def evaluate_pending(db: Session):
    pending = (
        db.query(Decision)
        .filter(
            Decision.executed.is_(True),
            Decision.actual_cost.isnot(None),
            Decision.actual_delay_days.isnot(None),
            Decision.roi_score.is_(None),
        )
        .all()
    )

    evaluated = []
    for decision in pending:
        cost_error = abs(decision.actual_cost - decision.predicted_cost) / max(decision.predicted_cost, 1.0)
        delay_error = abs(decision.actual_delay_days - decision.predicted_delay_days) / max(decision.predicted_delay_days, 1.0)

        # Positive score means the action performed better than the predicted baseline.
        roi = round(max(-1.0, 1.0 - (cost_error * 0.55 + delay_error * 0.45)), 4)
        decision.roi_score = roi

        if roi >= 0.5:
            decision.outcome = "Positive outcome"
        elif roi >= 0:
            decision.outcome = "Acceptable outcome"
        else:
            decision.outcome = "Negative outcome"

        evaluated.append(decision.id)

    db.commit()
    return evaluated


def should_retrain(db: Session) -> bool:
    evaluated_count = (
        db.query(Decision)
        .filter(Decision.roi_score.isnot(None))
        .count()
    )
    return evaluated_count > 0 and evaluated_count % 10 == 0


def retrain_and_record(db: Session):
    metadata = train_model()
    db.add(
        ModelRun(
            model_version=metadata["version"],
            samples=metadata["samples"],
            accuracy=metadata["accuracy"],
            created_at=datetime.utcnow(),
        )
    )
    db.commit()
    return metadata
