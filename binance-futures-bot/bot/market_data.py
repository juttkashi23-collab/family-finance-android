import ccxt
import pandas as pd

def make_exchange():
    # Public read-only market data only. No API credentials are loaded.
    return ccxt.binanceusdm({"enableRateLimit": True, "options": {"defaultType": "future"}})

def candles(exchange, symbol: str, timeframe: str, limit: int = 200) -> pd.DataFrame:
    rows = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    if not rows:
        raise RuntimeError(f"No candle data returned for {symbol} {timeframe}")
    frame = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    return frame.astype({"open": float, "high": float, "low": float, "close": float, "volume": float})
