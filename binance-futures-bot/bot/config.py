from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    mode: str = os.getenv("BOT_MODE", "read_only")
    markets: tuple[str, ...] = tuple(x.strip() for x in os.getenv(
        "MARKETS", "BTC/USDT,ETH/USDT,BNB/USDT,SOL/USDT"
    ).split(",") if x.strip())
    equity_usdt: float = float(os.getenv("EQUITY_USDT", "500"))
    risk_per_trade: float = float(os.getenv("RISK_PER_TRADE", "0.005"))
    daily_loss_limit: float = float(os.getenv("DAILY_LOSS_LIMIT", "0.01"))
    max_open_positions: int = int(os.getenv("MAX_OPEN_POSITIONS", "2"))
    max_leverage: float = float(os.getenv("MAX_LEVERAGE", "3"))

    def validate(self) -> None:
        if self.mode != "read_only":
            raise ValueError("This milestone is read-only. Execution modes are deliberately disabled.")
        if self.equity_usdt <= 0 or not 0 < self.risk_per_trade <= 0.01:
            raise ValueError("Invalid equity or risk setting.")
        if not 0 < self.daily_loss_limit <= 0.02:
            raise ValueError("Daily loss limit must be >0 and <=2%.")
        if self.max_open_positions < 1 or not 1 <= self.max_leverage <= 3:
            raise ValueError("Position count or leverage ceiling outside safe starter limits.")
