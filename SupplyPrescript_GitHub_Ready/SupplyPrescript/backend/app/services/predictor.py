from pathlib import Path
import json
import joblib
import pandas as pd
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

FEATURES = [
    "lead_time_days",
    "historical_delay_rate",
    "supplier_reliability",
    "inventory_days",
    "shipment_cost",
    "criticality",
    "quantity",
]

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = BASE_DIR / "data" / "supply_chain.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "supply_delay_model.joblib"
META_PATH = MODEL_DIR / "model_metadata.json"


def train_model():
    df = pd.read_csv(DATA_PATH)
    X = df[FEATURES]
    y = df["delayed"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=180,
        max_depth=4,
        learning_rate=0.06,
        subsample=0.9,
        colsample_bytree=0.9,
        objective="binary:logistic",
        eval_metric="logloss",
        random_state=42,
    )
    model.fit(X_train, y_train)

    accuracy = accuracy_score(y_test, model.predict(X_test))
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    metadata = {
        "model": "XGBoost",
        "version": "1.0.0",
        "samples": int(len(df)),
        "features": FEATURES,
        "accuracy": round(float(accuracy), 4),
    }
    META_PATH.write_text(json.dumps(metadata, indent=2))
    return metadata


def load_model():
    if not MODEL_PATH.exists():
        train_model()
    return joblib.load(MODEL_PATH)


def predict(features: dict):
    model = load_model()
    row = pd.DataFrame([[features[f] for f in FEATURES]], columns=FEATURES)
    probability = float(model.predict_proba(row)[0, 1])

    # A deterministic, interpretable delay estimate used by the optimization layer.
    base = max(1.0, features["lead_time_days"] * 0.28)
    risk_multiplier = 0.55 + probability * 2.4
    reliability_penalty = (1 - features["supplier_reliability"]) * 3.0
    predicted_days = max(1.0, base * risk_multiplier + reliability_penalty)
    return probability, float(round(predicted_days, 2))


if __name__ == "__main__":
    print(train_model())
