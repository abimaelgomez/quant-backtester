import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from strategies import StrategyFactory
from backtester import Backtester
from visualizer import Visualizer


def test_single_strategy():
    """Test single strategy execution"""
    print("Testing single strategy execution...")
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=90)
    
    df = DataLoader.load_from_yfinance("MSFT", str(start_date), str(end_date))
    df = TechnicalIndicators.calculate_indicators(df)
    df = DataLoader.prepare_dataframe(df)
    
    strategy = StrategyFactory.create("sma", short_period=20, long_period=50)
    backtester = Backtester()
    result = backtester.run(df, strategy)
    
    print(f"Strategy: {result['strategy_name']}")
    print(f"Total Return: {result['metrics']['total_return']:.2f}%")
    print(f"Sharpe Ratio: {result['metrics']['sharpe_ratio']:.2f}")
    print(f"Max Drawdown: {result['metrics']['max_drawdown']:.2f}%")
    print("Single strategy test passed\n")
    
    return result


def test_multiple_strategies():
    """Test multiple strategies execution"""
    print("Testing multiple strategies execution...")
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=180)
    
    df = DataLoader.load_from_yfinance("GOOGL", str(start_date), str(end_date))
    df = TechnicalIndicators.calculate_indicators(df)
    df = DataLoader.prepare_dataframe(df)
    
    strategies = [
        StrategyFactory.create("sma"),
        StrategyFactory.create("ema"),
        StrategyFactory.create("rsi"),
        StrategyFactory.create("buy_and_hold")
    ]
    
    backtester = Backtester()
    results = backtester.run_multiple_strategies(df, strategies)
    
    print(f"Executed {len(results)} strategies")
    for result in results:
        print(f"  - {result['strategy_name']}: {result['metrics']['sharpe_ratio']:.2f} Sharpe")
    
    rankings = Backtester.rank_strategies(results, metric="sharpe_ratio")
    print(f"\nTop strategy: {rankings[0][0]} (Sharpe: {rankings[0][1]:.2f})")
    print("Multiple strategies test passed\n")
    
    return results


if __name__ == "__main__":
    print("=" * 60)
    print("QUANTITATIVE BACKTESTING SYSTEM - VALIDATION TESTS")
    print("=" * 60 + "\n")
    
    try:
        result = test_single_strategy()
        results = test_multiple_strategies()
        
        print("=" * 60)
        print("ALL TESTS PASSED")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import traceback
        traceback.print_exc()
