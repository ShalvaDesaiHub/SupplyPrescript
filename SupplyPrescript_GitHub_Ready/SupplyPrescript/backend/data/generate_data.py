from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 500

products = ["Microchips", "Sensors", "Motors", "Batteries", "Displays"]
suppliers = ["Alpha Components", "Nova Industrial", "Vertex Parts", "Orbit Supply", "Prime Source"]
origins = ["Shenzhen", "Taipei", "Seoul", "Tokyo", "Singapore"]
destinations = ["Mumbai", "Pune", "Bengaluru", "Delhi", "Chennai"]

lead_time = rng.integers(4, 32, N)
delay_rate = rng.uniform(0.03, 0.42, N)
reliability = rng.uniform(0.55, 0.99, N)
inventory = rng.uniform(2, 25, N)
cost = rng.uniform(5000, 120000, N)
criticality = rng.uniform(0.25, 1.0, N)
quantity = rng.integers(50, 5000, N)

risk_signal = (
    0.07 * lead_time
    + 1.6 * delay_rate
    + 2.2 * (1 - reliability)
    + 0.04 * criticality
    - 0.045 * inventory
)
prob = 1 / (1 + np.exp(-(risk_signal - 1.8)))
delayed = rng.binomial(1, np.clip(prob, 0.03, 0.95))

df = pd.DataFrame({
    "shipment_id": np.arange(1, N + 1),
    "product": rng.choice(products, N),
    "supplier": rng.choice(suppliers, N),
    "origin": rng.choice(origins, N),
    "destination": rng.choice(destinations, N),
    "quantity": quantity,
    "lead_time_days": lead_time,
    "historical_delay_rate": np.round(delay_rate, 3),
    "supplier_reliability": np.round(reliability, 3),
    "inventory_days": np.round(inventory, 2),
    "shipment_cost": np.round(cost, 2),
    "criticality": np.round(criticality, 3),
    "delayed": delayed,
})

output = Path(__file__).resolve().parent / "supply_chain.csv"
df.to_csv(output, index=False)
print(f"Generated {len(df)} records -> {output}")
