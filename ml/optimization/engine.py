from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EconomicInputs:
    quantity_kg: float
    current_price_per_quintal: float
    future_price_per_quintal: float
    weight_loss_pct: float
    spoilage_pct: float
    storage_cost: float
    transport_cost: float
    other_costs: float
    immediate_selling_costs: float = 0.0
    storage_days: int = 14
    assumptions_are_user_supplied: bool = True


def _revenue(qty_kg: float, price_per_quintal: float) -> float:
    return (qty_kg / 100.0) * price_per_quintal


def evaluate(inputs: EconomicInputs) -> dict:
    current_revenue = _revenue(inputs.quantity_kg, inputs.current_price_per_quintal)
    current_net = current_revenue - inputs.immediate_selling_costs - inputs.transport_cost

    remaining_qty = (
        inputs.quantity_kg
        * (1 - inputs.weight_loss_pct / 100.0)
        * (1 - inputs.spoilage_pct / 100.0)
    )
    future_revenue = _revenue(remaining_qty, inputs.future_price_per_quintal)
    future_net = future_revenue - inputs.storage_cost - inputs.other_costs - inputs.transport_cost
    delta = future_net - current_net

    # Break-even future price: future_net == current_net
    denom = remaining_qty / 100.0
    extra_costs = inputs.storage_cost + inputs.other_costs + inputs.transport_cost
    break_even = (current_net + extra_costs) / denom if denom > 0 else None

    if delta > 1:
        action = "consider_storage"
        summary = "Expected net revenue from storing exceeds selling now under the stated assumptions."
    elif delta < -1:
        action = "sell_immediately"
        summary = "Selling now has the higher expected net revenue under the stated assumptions."
    else:
        action = "indifferent"
        summary = "The two options are approximately equal under the stated assumptions."

    # Sensitivity: vary future price ±10% and spoilage ±5 points
    sensitivity = []
    for price_mult in (0.9, 1.0, 1.1):
        for spoil in (
            max(inputs.spoilage_pct - 5, 0),
            inputs.spoilage_pct,
            inputs.spoilage_pct + 5,
        ):
            qty = inputs.quantity_kg * (1 - inputs.weight_loss_pct / 100.0) * (1 - spoil / 100.0)
            fut = _revenue(qty, inputs.future_price_per_quintal * price_mult) - inputs.storage_cost - inputs.other_costs - inputs.transport_cost
            sensitivity.append(
                {
                    "future_price_multiplier": price_mult,
                    "spoilage_pct": spoil,
                    "future_net": fut,
                    "advantage_vs_sell_now": fut - current_net,
                }
            )

    recommended_sell_qty = inputs.quantity_kg if action == "sell_immediately" else remaining_qty
    return {
        "current_revenue": current_revenue,
        "current_net": current_net,
        "future_sale_quantity_kg": remaining_qty,
        "future_revenue": future_revenue,
        "future_net": future_net,
        "net_difference": delta,
        "break_even_future_price": break_even,
        "recommended_action": action,
        "recommended_selling_quantity_kg": recommended_sell_qty,
        "suggested_storage_days": inputs.storage_days if action == "consider_storage" else 0,
        "summary": summary,
        "sensitivity": sensitivity,
        "scenario_type": "hypothetical_user_assumptions" if inputs.assumptions_are_user_supplied else "model_backed",
        "formulas": {
            "current_revenue": "(quantity_kg / 100) * current_price_per_quintal",
            "future_sale_quantity": "quantity_kg * (1 - weight_loss_pct/100) * (1 - spoilage_pct/100)",
            "future_revenue": "(future_sale_quantity / 100) * future_price_per_quintal",
            "future_net": "future_revenue - storage_cost - other_costs - transport_cost",
        },
        "assumptions": [
            "Quantity is expressed in kilograms and prices in INR per quintal (100 kg).",
            "Weight-loss and spoilage percentages are user-entered unless a validated storage model exists.",
            "No temperature/humidity sensor data is used.",
            "Transport cost is applied to both options in this implementation unless immediate selling costs are specified separately.",
        ],
    }
