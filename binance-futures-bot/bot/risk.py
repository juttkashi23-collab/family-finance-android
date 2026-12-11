from dataclasses import dataclass

@dataclass(frozen=True)
class RiskLimits:
    equity: float = 500.0
    risk_fraction: float = 0.005
    daily_loss_fraction: float = 0.01
    max_leverage: float = 3.0
    max_positions: int = 2

@dataclass(frozen=True)
class PositionPlan:
    quantity: float
    risk_usdt: float
    notional_usdt: float
    leverage_required: float

def size_position(entry: float, stop: float, limits: RiskLimits) -> PositionPlan:
    if entry <= 0 or stop <= 0 or entry == stop:
        raise ValueError("Entry and stop must be positive and different.")
    risk_budget = limits.equity * limits.risk_fraction
    quantity = risk_budget / abs(entry - stop)
    max_notional = limits.equity * limits.max_leverage
    quantity = min(quantity, max_notional / entry)
    notional = quantity * entry
    return PositionPlan(
        quantity=quantity,
        risk_usdt=quantity * abs(entry - stop),
        notional_usdt=notional,
        leverage_required=notional / limits.equity,
    )

def daily_loss_reached(realized_pnl: float, limits: RiskLimits) -> bool:
    return realized_pnl <= -(limits.equity * limits.daily_loss_fraction)
