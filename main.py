import subprocess
import sys
import os


def _ensure_deps():
    for pkg in ("rich", "readchar"):
        try:
            __import__(pkg)
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])


_ensure_deps()

from pathlib import Path
from datetime import datetime, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box
import readchar

sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from strategies import StrategyFactory
from backtester import Backtester
from dashboard import DashboardGenerator


# ---------------------------------------------------------------------------
# Paleta de cores — espelha o dashboard HTML
# ---------------------------------------------------------------------------
C_PRIMARY  = "rgb(99,102,241)"   # --primary: #6366f1
C_INFO     = "rgb(56,189,248)"   # --info:    #38bdf8
C_MUTED    = "rgb(148,163,184)"  # --muted:   #94a3b8
C_SUCCESS  = "rgb(34,197,94)"    # --success: #22c55e
C_DANGER   = "rgb(239,68,68)"    # --danger:  #ef4444
C_WARNING  = "rgb(245,158,11)"   # --warning: #f59e0b
C_SELECTED = "bold bright_white on rgb(31,41,55)"
C_BORDER   = "rgb(99,102,241)"

console = Console()

TICKERS = [
    ("AAPL",    "Apple Inc."),
    ("MSFT",    "Microsoft Corp."),
    ("GOOGL",   "Alphabet Inc."),
    ("TSLA",    "Tesla Inc."),
    ("AMZN",    "Amazon.com Inc."),
    ("META",    "Meta Platforms"),
    ("NVDA",    "NVIDIA Corp."),
    ("BTC-USD", "Bitcoin"),
    ("ETH-USD", "Ethereum"),
    ("SPY",     "S&P 500 ETF"),
    ("QQQ",     "Nasdaq 100 ETF"),
    ("CUSTOM",  "Digitar ticker personalizado..."),
]


def _limpar():
    os.system("cls" if os.name == "nt" else "clear")


def _cabecalho():
    console.print(Panel(
        Text("QuantBackTester — Backtesting Quantitativo", justify="center", style=f"bold {C_PRIMARY}"),
        subtitle=f"[{C_MUTED}]Período de análise: últimos 12 meses[/{C_MUTED}]",
        border_style=C_BORDER,
        box=box.ROUNDED,
        padding=(0, 2),
    ))


def select_ticker() -> str:
    """Menu interativo com setas para selecionar o ativo."""
    idx = 0
    while True:
        _limpar()
        _cabecalho()
        console.print(f"\n  [{C_INFO}]Selecione o ativo para análise[/{C_INFO}]\n")

        for i, (symbol, desc) in enumerate(TICKERS):
            if i == idx:
                console.print(f"  [{C_SELECTED}] ❯ {symbol:<9} — {desc} [/{C_SELECTED}]")
            else:
                console.print(f"  [{C_MUTED}]   {symbol:<9} — {desc}[/{C_MUTED}]")

        console.print(f"\n  [{C_MUTED}]setas ↑↓ navegar   Enter selecionar   ESC sair[/{C_MUTED}]")

        key = readchar.readkey()

        if key == readchar.key.UP:
            idx = (idx - 1) % len(TICKERS)
        elif key == readchar.key.DOWN:
            idx = (idx + 1) % len(TICKERS)
        elif key == readchar.key.ENTER:
            symbol, _ = TICKERS[idx]
            if symbol == "CUSTOM":
                _limpar()
                _cabecalho()
                console.print(f"\n  [{C_INFO}]Digite o ticker (ex: PETR4.SA, EURUSD=X):[/{C_INFO}] ", end="")
                custom = input().strip().upper()
                return custom if custom else "AAPL"
            return symbol
        elif key == readchar.key.ESC:
            _limpar()
            console.print(f"\n  [{C_MUTED}]Saindo...[/{C_MUTED}]\n")
            sys.exit(0)


def print_metrics_table(results):
    print("\n" + "=" * 120)
    print("BACKTESTING RESULTS")
    print("=" * 120)

    header = f"{'Strategy':<30} {'Return %':>12} {'Annual %':>12} {'Sharpe':>10} {'Max DD %':>12} {'Calmar':>10} {'Trades':>8}"
    print(header)
    print("-" * 120)

    for result in results:
        metrics = result["metrics"]
        name = result["strategy_name"][:30]
        print(f"{name:<30} "
              f"{metrics['total_return']:>11.2f}% "
              f"{metrics['annual_return']:>11.2f}% "
              f"{metrics['sharpe_ratio']:>9.2f} "
              f"{metrics['max_drawdown']:>11.2f}% "
              f"{metrics['calmar_ratio']:>9.2f} "
              f"{metrics.get('total_trades', 0):>7.0f}")

    print("=" * 120)


def print_ranking(rankings):
    print("\n" + "=" * 50)
    print("STRATEGY RANKING (by Sharpe Ratio)")
    print("=" * 50)

    for position, (strategy_name, sharpe) in enumerate(rankings, 1):
        print(f"{position}. {strategy_name:<40} Sharpe: {sharpe:>8.2f}")

    print("=" * 50)


def main():
    ticker = select_ticker()

    _limpar()
    _cabecalho()
    console.print(f"\n  [{C_SUCCESS}]Ativo selecionado: [bold]{ticker}[/bold][/{C_SUCCESS}]\n")

    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=365)

    console.print(f"  [{C_MUTED}]Carregando dados de {start_date} até {end_date}...[/{C_MUTED}]")
    df = DataLoader.load_from_yfinance(ticker, str(start_date), str(end_date))
    console.print(f"  [{C_SUCCESS}]Dados carregados: {len(df)} barras[/{C_SUCCESS}]\n")

    console.print(f"  [{C_MUTED}]Calculando indicadores técnicos...[/{C_MUTED}]")
    df = TechnicalIndicators.calculate_indicators(df, sma_short=20, sma_long=50, rsi_period=14)
    df = DataLoader.prepare_dataframe(df)

    console.print(f"  [{C_MUTED}]Criando estratégias...[/{C_MUTED}]")
    strategies = [
        StrategyFactory.create("sma", short_period=20, long_period=50),
        StrategyFactory.create("ema", short_period=12, long_period=26),
        StrategyFactory.create("rsi", rsi_period=14, oversold=30, overbought=70),
        StrategyFactory.create("buy_and_hold"),
    ]

    console.print(f"  [{C_MUTED}]Executando backtest com {len(strategies)} estratégias...[/{C_MUTED}]\n")
    backtester = Backtester()
    results = backtester.run_multiple_strategies(df, strategies)

    print_metrics_table(results)

    rankings = Backtester.rank_strategies(results, metric="sharpe_ratio")
    print_ranking(rankings)

    console.print(f"\n  [{C_MUTED}]Gerando dashboard...[/{C_MUTED}]")
    ticker_name = next((desc for sym, desc in TICKERS if sym == ticker), ticker)
    asset_info = {"ticker": ticker, "name": ticker_name}
    dashboard_path = DashboardGenerator.generate_dashboard(results, asset_info=asset_info)
    console.print(f"  [{C_SUCCESS}]Dashboard gerado: [bold]{dashboard_path}[/bold][/{C_SUCCESS}]")
    console.print(f"  [{C_INFO}]Abra no navegador: [bold]{Path(dashboard_path).absolute()}[/bold][/{C_INFO}]\n")

    console.print(f"  [{C_SUCCESS}]Backtesting concluído com sucesso![/{C_SUCCESS}]\n")


if __name__ == "__main__":
    main()
