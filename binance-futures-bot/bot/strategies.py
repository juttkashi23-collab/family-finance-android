from dataclasses import dataclass
import pandas as pd
from .indicators import ema, rsi, atr

@dataclass(frozen=True)
class Signal:
    strategy: str
    side: str
    entry: float
    stop: float
    target: float
    reason: str

def _signal(frame: pd.DataFrame, strategy: str, fast: int, slow: int,
            stop_atr: float, reward_risk: float) -> Signal | None:
    if len(frame) < max(slow + 5, 40):
        return None
    close = frame["close"]
    fast_ema, slow_ema = ema(close, fast), ema(close, slow)
    momentum = rsi(close)
    volatility = atr(frame)
    row = frame.iloc[-1]
    entry = float(row["close"])
    a = float(volatility.iloc[-1])
    rv = float(momentum.iloc[-1])
    if not (entry > 0 and a > 0 and pd.notna(rv)):
        return None
    trend_up = fast_ema.iloc[-1] > slow_ema.iloc[-1]
    trend_down = fast_ema.iloc[-1] < slow_ema.iloc[-1]
    # Avoid chasing extreme momentum.
    if trend_up and 50 < rv < 68:
        stop = entry - stop_atr * a
        return Signal(strategy, "long", entry, stop, entry + reward_risk * (entry-stop),
                      f"EMA uptrend; RSI {rv:.1f}; ATR stop")
    if trend_down and 32 < rv < 50:
        stop = entry + stop_atr * a
        return Signal(strategy, "short", entry, stop, entry - reward_risk * (stop-entry),
                      f"EMA downtrend; RSI {rv:.1f}; ATR stop")
    return None

def scalping_signal(frame_5m: pd.DataFrame, frame_15m: pd.DataFrame) -> Signal | None:
    if len(frame_15m) < 40:
        return None
    trend = ema(frame_15m["close"], 20).iloc[-1] - ema(frame_15m["close"], 50).iloc[-1]
    sig = _signal(frame_5m, "scalping", 9, 21, 1.5, 1.5)
    if sig and ((sig.side == "long" and trend > 0) or (sig.side == "short" and trend < 0)):
        return sig
    return None

def swing_signal(frame_4h: pd.DataFrame, frame_1d: pd.DataFrame) -> Signal | None:
    if len(frame_1d) < 60:
        return None
    trend = ema(frame_1d["close"], 20).iloc[-1] - ema(frame_1d["close"], 50).iloc[-1]
    sig = _signal(frame_4h, "swing", 20, 50, 2.0, 2.0)
    if sig and ((sig.side == "long" and trend > 0) or (sig.side == "short" and trend < 0)):
        return sig
    return None
