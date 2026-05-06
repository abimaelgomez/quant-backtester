import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from config import INITIAL_CAPITAL, COMMISSION, SLIPPAGE
from metrics import PerformanceMetrics
from strategies import Strategy


@dataclass
class Trade:
    entry_date: str
    entry_price: float
    entry_size: float
    exit_date: str
    exit_price: float
    exit_size: float
    pnl: float
    pnl_pct: float
    return_pct: float


class Backtester:
    
    def __init__(self, initial_capital: float = INITIAL_CAPITAL, 
                 commission: float = COMMISSION, slippage: float = SLIPPAGE):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
    
    def run(self, df: pd.DataFrame, strategy: Strategy) -> Dict:
        """Execute backtest and return results"""
        df = df.copy()
        
        signals = strategy.generate_signals(df)
        df["signal"] = signals
        
        equity_curve = np.full(len(df), self.initial_capital, dtype=float)
        trades = []
        cash = float(self.initial_capital)
        position = 0
        entry_price = 0.0
        entry_date = None
        entry_size = 0.0
        entry_value = 0.0
        entry_commission = 0.0
        
        for i in range(len(df)):
            current_price = df.iloc[i]["close"]
            
            if signals[i] == 1 and position == 0:
                entry_price = current_price * (1 + self.slippage)
                entry_date = df.iloc[i].get("date", i)
                entry_value = cash * 0.95
                entry_size = entry_value / entry_price if entry_price > 0 else 0.0
                entry_commission = entry_value * self.commission
                
                if entry_size > 0 and cash >= entry_value + entry_commission:
                    cash -= entry_value + entry_commission
                    position = 1
            
            elif signals[i] == -1 and position == 1:
                exit_price = current_price * (1 - self.slippage)
                exit_size = entry_size
                exit_value = exit_price * exit_size
                exit_commission = exit_value * self.commission
                pnl = (exit_value - exit_commission) - (entry_value + entry_commission)
                cash += exit_value - exit_commission
                
                exit_date = df.iloc[i].get("date", i)
                return_pct = ((exit_price - entry_price) / entry_price) * 100
                
                trades.append(Trade(
                    entry_date=str(entry_date),
                    entry_price=entry_price,
                    entry_size=entry_size,
                    exit_date=str(exit_date),
                    exit_price=exit_price,
                    exit_size=exit_size,
                    pnl=pnl,
                    pnl_pct=(pnl / (entry_price * entry_size)) * 100,
                    return_pct=return_pct
                ))
                
                position = 0
                entry_size = 0.0
                entry_value = 0.0
                entry_commission = 0.0
            
            if position == 1:
                equity_curve[i] = cash + (entry_size * current_price)
            else:
                equity_curve[i] = cash
        
        # IMPORTANTE: Fechar posição aberta no final
        if position == 1 and len(df) > 0:
            final_price = df.iloc[-1]["close"]
            exit_size = entry_size
            exit_value = final_price * exit_size
            exit_commission = exit_value * self.commission
            pnl = (exit_value - exit_commission) - (entry_value + entry_commission)
            cash += exit_value - exit_commission
            
            return_pct = ((final_price - entry_price) / entry_price) * 100
            
            trades.append(Trade(
                entry_date=str(entry_date),
                entry_price=entry_price,
                entry_size=entry_size,
                exit_date=str(df.iloc[-1].get("date", len(df) - 1)),
                exit_price=final_price,
                exit_size=exit_size,
                pnl=pnl,
                pnl_pct=(pnl / (entry_price * entry_size)) * 100,
                return_pct=return_pct
            ))
            
            equity_curve[-1] = cash
        
        metrics = PerformanceMetrics.calculate_all_metrics(equity_curve, trades)
        
        return {
            "strategy_name": strategy.name,
            "equity_curve": equity_curve,
            "trades": trades,
            "signals": signals,
            "dataframe": df,
            "metrics": metrics
        }
    
    def run_multiple_strategies(self, df: pd.DataFrame, 
                               strategies: List[Strategy]) -> List[Dict]:
        """Run multiple strategies and return results for all"""
        results = []
        
        for strategy in strategies:
            result = self.run(df, strategy)
            results.append(result)
        
        return results
    
    @staticmethod
    def rank_strategies(results: List[Dict], metric: str = "sharpe_ratio") -> List[Tuple[str, float]]:
        """Rank strategies by a given metric"""
        rankings = []
        
        for result in results:
            strategy_name = result["strategy_name"]
            metric_value = result["metrics"].get(metric, 0)
            rankings.append((strategy_name, metric_value))
        
        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings
