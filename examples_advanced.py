"""
Advanced Usage Examples

This file demonstrates advanced usage patterns of the quantitative backtesting system.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np

sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from strategies import Strategy, StrategyFactory, SMAStrategy, RSIStrategy
from backtester import Backtester
from visualizer import Visualizer
import pandas as pd


# Example 1: Custom Strategy Implementation
class MomentumStrategy(Strategy):
    """
    A custom momentum-based strategy.
    Buy when price is above SMA and RSI > 50.
    Sell when price crosses below SMA or RSI < 50.
    """
    
    def __init__(self, sma_period: int = 50, rsi_period: int = 14):
        super().__init__(f"Momentum ({sma_period}/{rsi_period})")
        self.sma_period = sma_period
        self.rsi_period = rsi_period
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        signals = np.zeros(len(df))
        
        price = df["close"].values
        sma = df["sma_long"].values if "sma_long" in df.columns else \
              TechnicalIndicators.sma(price, self.sma_period)
        rsi = df["rsi"].values if "rsi" in df.columns else \
              TechnicalIndicators.rsi(price, self.rsi_period)
        
        for i in range(1, len(df)):
            prev_above_sma = price[i-1] > sma[i-1]
            curr_above_sma = price[i] > sma[i]
            
            if not prev_above_sma and curr_above_sma and rsi[i] > 50:
                signals[i] = 1
            elif prev_above_sma and not curr_above_sma:
                signals[i] = -1
            elif curr_above_sma and rsi[i] < 50 and rsi[i-1] >= 50:
                signals[i] = -1
        
        return signals


# Example 2: Parameter Optimization
def optimize_sma_parameters(df: pd.DataFrame, short_range: tuple, long_range: tuple):
    """
    Optimize SMA parameters by grid search.
    
    Args:
        df: DataFrame with OHLCV data
        short_range: Tuple (min, max) for short SMA period
        long_range: Tuple (min, max) for long SMA period
    
    Returns:
        Dictionary with best parameters and metrics
    """
    print("Starting SMA parameter optimization...")
    print(f"Short period range: {short_range[0]}-{short_range[1]}")
    print(f"Long period range: {long_range[0]}-{long_range[1]}\n")
    
    backtester = Backtester()
    best_result = None
    best_sharpe = -float('inf')
    
    for short in range(short_range[0], short_range[1] + 1):
        for long in range(long_range[0], long_range[1] + 1):
            if short >= long:
                continue
            
            df_temp = df.copy()
            df_temp = TechnicalIndicators.calculate_indicators(
                df_temp, sma_short=short, sma_long=long
            )
            
            strategy = SMAStrategy(short_period=short, long_period=long)
            result = backtester.run(df_temp, strategy)
            
            sharpe = result['metrics']['sharpe_ratio']
            if sharpe > best_sharpe:
                best_sharpe = sharpe
                best_result = {
                    'short_period': short,
                    'long_period': long,
                    'sharpe_ratio': sharpe,
                    'total_return': result['metrics']['total_return'],
                    'max_drawdown': result['metrics']['max_drawdown'],
                    'result': result
                }
    
    print(f"Best parameters found:")
    print(f"  Short Period: {best_result['short_period']}")
    print(f"  Long Period: {best_result['long_period']}")
    print(f"  Sharpe Ratio: {best_result['sharpe_ratio']:.2f}")
    print(f"  Total Return: {best_result['total_return']:.2f}%")
    print(f"  Max Drawdown: {best_result['max_drawdown']:.2f}%\n")
    
    return best_result


# Example 3: Multi-Asset Backtesting
def backtest_multiple_assets(symbols: list, strategies: list, start_date: str, end_date: str):
    """
    Run backtests across multiple assets.
    
    Args:
        symbols: List of asset symbols
        strategies: List of Strategy objects
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
    
    Returns:
        Dictionary with results for each asset
    """
    print(f"Backtesting {len(symbols)} assets with {len(strategies)} strategies...\n")
    
    all_results = {}
    backtester = Backtester()
    
    for symbol in symbols:
        try:
            print(f"Loading {symbol}...")
            df = DataLoader.load_from_yfinance(symbol, start_date, end_date)
            df = TechnicalIndicators.calculate_indicators(df)
            df = DataLoader.prepare_dataframe(df)
            
            print(f"Running backtests for {symbol}...")
            results = backtester.run_multiple_strategies(df, strategies)
            all_results[symbol] = results
            
            rankings = Backtester.rank_strategies(results, metric="sharpe_ratio")
            best = rankings[0]
            print(f"  Best strategy: {best[0]} (Sharpe: {best[1]:.2f})\n")
            
        except Exception as e:
            print(f"Error processing {symbol}: {e}\n")
    
    return all_results


# Example 4: Walk-Forward Analysis
def walk_forward_analysis(df: pd.DataFrame, strategy: Strategy, 
                         train_period: int = 252, test_period: int = 63):
    """
    Perform walk-forward analysis (out-of-sample testing).
    
    Args:
        df: DataFrame with OHLCV data
        strategy: Strategy object
        train_period: Training period length (days)
        test_period: Testing period length (days)
    
    Returns:
        Dictionary with in-sample and out-of-sample results
    """
    print("Running walk-forward analysis...")
    
    backtester = Backtester()
    in_sample_results = []
    out_of_sample_results = []
    
    total_length = len(df)
    windows = []
    
    for start_idx in range(0, total_length - train_period - test_period, test_period):
        train_end = start_idx + train_period
        test_end = train_end + test_period
        
        windows.append({
            'train': (start_idx, train_end),
            'test': (train_end, test_end)
        })
    
    for i, window in enumerate(windows):
        print(f"  Window {i+1}/{len(windows)}...", end=" ")
        
        train_df = df.iloc[window['train'][0]:window['train'][1]].reset_index(drop=True)
        test_df = df.iloc[window['test'][0]:window['test'][1]].reset_index(drop=True)
        
        is_result = backtester.run(train_df, strategy)
        in_sample_results.append(is_result['metrics']['sharpe_ratio'])
        
        oos_result = backtester.run(test_df, strategy)
        out_of_sample_results.append(oos_result['metrics']['sharpe_ratio'])
        
        print(f"IS: {is_result['metrics']['sharpe_ratio']:.2f}, "
              f"OOS: {oos_result['metrics']['sharpe_ratio']:.2f}")
    
    in_sample_avg = np.mean(in_sample_results)
    oos_avg = np.mean(out_of_sample_results)
    degradation = ((in_sample_avg - oos_avg) / abs(in_sample_avg)) * 100 if in_sample_avg != 0 else 0
    
    print(f"\nWalk-Forward Results:")
    print(f"  In-Sample Sharpe (avg): {in_sample_avg:.2f}")
    print(f"  Out-of-Sample Sharpe (avg): {oos_avg:.2f}")
    print(f"  Performance Degradation: {degradation:.2f}%\n")
    
    return {
        'in_sample': in_sample_results,
        'out_of_sample': out_of_sample_results,
        'degradation': degradation
    }


# Example 5: Comparing Strategy Robustness
def compare_strategy_robustness(df: pd.DataFrame, strategies: list, splits: int = 5):
    """
    Compare strategy robustness across different time periods.
    
    Args:
        df: DataFrame with OHLCV data
        strategies: List of Strategy objects
        splits: Number of time periods to split data into
    
    Returns:
        Dictionary with robustness metrics for each strategy
    """
    print(f"Testing strategy robustness across {splits} time periods...\n")
    
    backtester = Backtester()
    period_length = len(df) // splits
    
    robustness_results = {s.name: {'sharpe_values': [], 'return_values': []} 
                          for s in strategies}
    
    for split in range(splits):
        start_idx = split * period_length
        end_idx = start_idx + period_length
        period_df = df.iloc[start_idx:end_idx].reset_index(drop=True)
        
        print(f"Period {split+1}/{splits}...")
        
        for strategy in strategies:
            result = backtester.run(period_df, strategy)
            sharpe = result['metrics']['sharpe_ratio']
            ret = result['metrics']['total_return']
            
            robustness_results[strategy.name]['sharpe_values'].append(sharpe)
            robustness_results[strategy.name]['return_values'].append(ret)
    
    print("\nRobustness Analysis (consistency across time periods):")
    for strategy_name, values in robustness_results.items():
        sharpe_std = np.std(values['sharpe_values'])
        return_std = np.std(values['return_values'])
        
        print(f"\n{strategy_name}:")
        print(f"  Sharpe Std Dev: {sharpe_std:.4f} (lower is more consistent)")
        print(f"  Return Std Dev: {return_std:.2f}%")
    
    return robustness_results


# Example 6: Drawdown Analysis
def analyze_drawdowns(result: dict):
    """
    Detailed drawdown analysis.
    
    Args:
        result: Backtest result dictionary
    
    Returns:
        Dictionary with drawdown statistics
    """
    equity = result['equity_curve']
    running_max = np.maximum.accumulate(equity)
    drawdown = (equity - running_max) / running_max
    
    max_dd_idx = np.argmin(drawdown)
    max_dd_value = drawdown[max_dd_idx]
    
    # Find recovery
    recovery_idx = None
    for i in range(max_dd_idx + 1, len(equity)):
        if equity[i] >= running_max[max_dd_idx]:
            recovery_idx = i
            break
    
    recovery_period = recovery_idx - max_dd_idx if recovery_idx else None
    
    dd_stats = {
        'max_drawdown': max_dd_value * 100,
        'max_drawdown_idx': max_dd_idx,
        'recovery_idx': recovery_idx,
        'recovery_period': recovery_period,
        'current_drawdown': drawdown[-1] * 100
    }
    
    print(f"\nDrawdown Analysis - {result['strategy_name']}:")
    print(f"  Maximum Drawdown: {dd_stats['max_drawdown']:.2f}%")
    print(f"  Occurred at bar: {dd_stats['max_drawdown_idx']}")
    if recovery_period:
        print(f"  Recovery period: {recovery_period} bars")
    else:
        print(f"  Recovery: Not recovered by end of period")
    print(f"  Current Drawdown: {dd_stats['current_drawdown']:.2f}%")
    
    return dd_stats


def main():
    """Run all advanced examples"""
    
    print("=" * 70)
    print("QUANTITATIVE BACKTESTING SYSTEM - ADVANCED EXAMPLES")
    print("=" * 70 + "\n")
    
    # Load sample data
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=365)
    
    print("Loading data...")
    df = DataLoader.load_from_yfinance("AAPL", str(start_date), str(end_date))
    df = TechnicalIndicators.calculate_indicators(df)
    df = DataLoader.prepare_dataframe(df)
    print(f"Loaded {len(df)} bars\n")
    
    # Example 1: Custom Strategy
    print("=" * 70)
    print("EXAMPLE 1: CUSTOM MOMENTUM STRATEGY")
    print("=" * 70)
    custom_strategy = MomentumStrategy()
    backtester = Backtester()
    result = backtester.run(df, custom_strategy)
    print(f"Sharpe Ratio: {result['metrics']['sharpe_ratio']:.2f}")
    print(f"Total Return: {result['metrics']['total_return']:.2f}%\n")
    
    # Example 2: Parameter Optimization
    print("=" * 70)
    print("EXAMPLE 2: PARAMETER OPTIMIZATION")
    print("=" * 70)
    optimize_sma_parameters(df, short_range=(10, 25), long_range=(40, 60))
    
    # Example 3: Multi-Asset
    print("=" * 70)
    print("EXAMPLE 3: MULTI-ASSET BACKTESTING")
    print("=" * 70)
    symbols = ["AAPL", "MSFT", "GOOGL"]
    strategies = [
        StrategyFactory.create("sma"),
        StrategyFactory.create("rsi"),
    ]
    results = backtest_multiple_assets(symbols, strategies, str(start_date), str(end_date))
    
    # Example 4: Walk-Forward Analysis
    print("=" * 70)
    print("EXAMPLE 4: WALK-FORWARD ANALYSIS")
    print("=" * 70)
    wf_result = walk_forward_analysis(df, StrategyFactory.create("sma"))
    
    # Example 5: Robustness Testing
    print("=" * 70)
    print("EXAMPLE 5: STRATEGY ROBUSTNESS")
    print("=" * 70)
    strategies = [
        StrategyFactory.create("sma"),
        StrategyFactory.create("ema"),
        StrategyFactory.create("rsi")
    ]
    robustness = compare_strategy_robustness(df, strategies)
    
    # Example 6: Drawdown Analysis
    print("=" * 70)
    print("EXAMPLE 6: DETAILED DRAWDOWN ANALYSIS")
    print("=" * 70)
    analyze_drawdowns(result)
    
    print("\n" + "=" * 70)
    print("ADVANCED EXAMPLES COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
