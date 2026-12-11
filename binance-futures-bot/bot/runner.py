from .config import Settings
from .market_data import make_exchange, candles
from .strategies import scalping_signal, swing_signal
from .risk import RiskLimits, size_position

def main():
    settings = Settings()
    settings.validate()
    exchange = make_exchange()
    limits = RiskLimits(
        equity=settings.equity_usdt,
        risk_fraction=settings.risk_per_trade,
        daily_loss_fraction=settings.daily_loss_limit,
        max_leverage=settings.max_leverage,
        max_positions=settings.max_open_positions,
    )
    print("BINANCE FUTURES BOT — READ-ONLY MARKET SCANNER")
    print("No API keys loaded. No orders can be placed by this milestone.")
    for symbol in settings.markets:
        print(f"\n=== {symbol} ===")
        try:
            s5, s15 = candles(exchange, symbol, "5m"), candles(exchange, symbol, "15m")
            h4, d1 = candles(exchange, symbol, "4h"), candles(exchange, symbol, "1d")
            found = False
            for signal in (scalping_signal(s5, s15), swing_signal(h4, d1)):
                if signal is None:
                    continue
                plan = size_position(signal.entry, signal.stop, limits)
                print(f"{signal.strategy}: {signal.side.upper()} | entry={signal.entry:.6f} "
                      f"stop={signal.stop:.6f} target={signal.target:.6f}")
                print(f"  risk≈{plan.risk_usdt:.2f} USDT | notional≈{plan.notional_usdt:.2f} USDT")
                print(f"  {signal.reason}")
                found = True
            if not found:
                print("No qualifying signal.")
        except Exception as exc:
            print(f"Market scan failed safely: {type(exc).__name__}: {exc}")

if __name__ == "__main__":
    main()
