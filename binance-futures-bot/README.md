# Binance Futures Bot — Safe Foundation

An isolated Python starter for scanning BTC/USDT, ETH/USDT, BNB/USDT and SOL/USDT perpetual markets. It contains separate scalping and swing signal engines, a shared risk calculator, a market-data adapter and tests.

## Safety status
- **Live trading is not implemented or enabled.**
- The runner is read-only: it fetches candles and prints signals.
- No order-placement function is included in this first milestone.
- Never commit API keys. Start with public market data; use a dedicated Binance Futures Demo/Testnet key only when a later, separately reviewed demo execution milestone is ready.
- Do not use this scaffold with real funds. Backtest and demo-test before considering live trading.

## Strategies
- Scalping: 5m signals with 15m trend confirmation.
- Swing: 4h signals with 1d trend confirmation.
- EMA trend, RSI momentum and ATR-based stop distance.
- Shared risk sizing: 0.5% of equity per trade, 1% daily stop, maximum 2 positions, 3x notional ceiling. These are conservative *starting parameters*, not guarantees.

Signals are educational rule-based outputs, not financial advice or a promise of profitability. Fees, funding, spread, slippage, liquidation distance and exchange filters must be included in full backtests before execution.

## Setup
Python 3.11+

```bash
cd binance-futures-bot
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m bot.runner
```

The first run uses public market data and does not require API credentials. Review the output and run tests with `python -m unittest discover -s tests -t . -v`.

## Next milestones
1. Historical-data downloader and realistic backtester (fees, funding, slippage).
2. Paper portfolio and persistent daily risk state.
3. Binance Futures Demo adapter and order lifecycle reconciliation.
4. Security review and jurisdiction/account eligibility check.
5. Only after independent validation: separately approved live execution design with IP allowlisting, withdrawals disabled, hard caps and a manual kill switch.
