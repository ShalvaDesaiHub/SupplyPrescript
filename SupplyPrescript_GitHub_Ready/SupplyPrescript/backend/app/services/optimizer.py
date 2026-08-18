from dataclasses import dataclass
from scipy.optimize import linprog


@dataclass
class Action:
    name: str
    incremental_cost: float
    expected_delay: float
    capacity: float
    explanation: str


def build_actions(shipment, predicted_delay: float):
    # Portfolio-friendly synthetic action economics.
    # The source specification explicitly requires Air Freight,
    # Secondary Supplier and Delay Launch alternatives.
    air = Action(
        "Air Freight",
        max(9000.0, shipment.shipment_cost * 1.9),
        max(1.0, predicted_delay * 0.18),
        1.0,
        "Fastest recovery; higher transportation cost.",
    )
    secondary = Action(
        "Secondary Supplier",
        max(4500.0, shipment.shipment_cost * 0.10),
        max(2.0, predicted_delay * 0.42),
        1.0,
        "Adds supplier premium while reducing disruption exposure.",
    )
    delay_launch = Action(
        "Delay Launch",
        0.0,
        predicted_delay + 3.0,
        1.0,
        "Avoids expedite spend but accepts a slower launch.",
    )
    return [air, secondary, delay_launch]


def optimize_actions(shipment, predicted_delay: float):
    actions = build_actions(shipment, predicted_delay)

    # Hard budget: 25% of shipment value + a fixed operational allowance.
    budget = max(20000.0, shipment.shipment_cost * 0.25 + 5000.0)

    # Solve a simple one-choice LP for each candidate action:
    # x_i ∈ [0,1], sum(x)=1 and cost <= budget.
    candidates = []
    for action in actions:
        c = [action.incremental_cost]
        result = linprog(
            c=c,
            A_ub=[[action.incremental_cost]],
            b_ub=[budget],
            A_eq=[[1.0]],
            b_eq=[1.0],
            bounds=[(0.0, 1.0)],
            method="highs",
        )
        if not result.success:
            continue
        if action.incremental_cost > budget + 1e-6:
            continue

        # Lower score is better: weighted business loss.
        score = (
            action.incremental_cost / max(budget, 1.0)
            + action.expected_delay / max(predicted_delay, 1.0) * 1.35
        )
        candidates.append((action, float(score)))

    # Every returned recommendation must satisfy the hard budget constraint.
    candidates.sort(key=lambda item: item[1])
    if len(candidates) < 3:
        raise ValueError("Optimization constraints do not permit three feasible alternatives.")

    return [
        {
            "action": action.name,
            "rank": idx,
            "predicted_cost": round(action.incremental_cost, 2),
            "predicted_delay_days": round(action.expected_delay, 2),
            "predicted_score": round(score, 4),
            "rationale": action.explanation,
            "budget": round(budget, 2),
            "feasible": action.incremental_cost <= budget + 1e-6,
        }
        for idx, (action, score) in enumerate(candidates[:3], start=1)
    ]
