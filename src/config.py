import os
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"

CACHE_DIR.mkdir(parents=True, exist_ok=True)

ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "demo")
ENABLE_CACHE = True
CACHE_EXPIRY_DAYS = 7

INITIAL_CAPITAL = 100000.0
COMMISSION = 0.001
SLIPPAGE = 0.0005

RISK_FREE_RATE = 0.045
TRADING_DAYS_PER_YEAR = 252
