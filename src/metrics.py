import numpy as np
import pandas as pd
from typing import Dict
from config import RISK_FREE_RATE, TRADING_DAYS_PER_YEAR


class PerformanceMetrics:
    
    @staticmethod
    def total_return(equity_curve: np.ndarray) -> float:
        """Calculate total return as percentage"""
        if len(equity_curve) == 0 or equity_curve[0] == 0:
            return 0.0
        return ((equity_curve[-1] - equity_curve[0]) / equity_curve[0]) * 100
    
    @staticmethod
    def annual_return(equity_curve: np.ndarray, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
        """Calculate annualized return"""
        total_return = PerformanceMetrics.total_return(equity_curve) / 100
        n_periods = len(equity_curve)
        years = n_periods / periods_per_year
        
        if years <= 0 or total_return < -0.99:
            return 0.0
        
        try:
            annualized = ((1 + total_return) ** (1 / years)) - 1
            return annualized * 100 if not np.isnan(annualized) else 0.0
        except:
            return 0.0
    
    @staticmethod
    def volatility(equity_curve: np.ndarray, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
        """Calculate annualized volatility"""
        if len(equity_curve) < 2:
            return 0.0
        
        previous_equity = equity_curve[:-1]
        returns = np.divide(
            np.diff(equity_curve),
            previous_equity,
            out=np.zeros_like(previous_equity, dtype=float),
            where=previous_equity != 0
        )
        returns = returns[np.isfinite(returns)]
        if len(returns) == 0:
            return 0.0
        daily_vol = np.std(returns)
        annualized_vol = daily_vol * np.sqrt(periods_per_year)
        
        return annualized_vol * 100
    
    @staticmethod
    def sharpe_ratio(equity_curve: np.ndarray, risk_free_rate: float = RISK_FREE_RATE,
                     periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
        """Calculate Sharpe Ratio (annualized)"""
        if len(equity_curve) < 2:
            return 0.0
        
        previous_equity = equity_curve[:-1]
        returns = np.divide(
            np.diff(equity_curve),
            previous_equity,
            out=np.zeros_like(previous_equity, dtype=float),
            where=previous_equity != 0
        )
        returns = returns[np.isfinite(returns)]
        if len(returns) == 0:
            return 0.0
        excess_returns = returns - (risk_free_rate / periods_per_year)
        
        daily_sharpe = np.mean(excess_returns) / (np.std(excess_returns) + 1e-9)
        annualized_sharpe = daily_sharpe * np.sqrt(periods_per_year)
        
        return annualized_sharpe
    
    @staticmethod
    def maximum_drawdown(equity_curve: np.ndarray) -> float:
        """Calculate maximum drawdown as percentage"""
        if len(equity_curve) == 0:
            return 0.0
        
        running_max = np.maximum.accumulate(equity_curve)
        drawdown = (equity_curve - running_max) / running_max
        
        return np.min(drawdown) * 100
    
    @staticmethod
    def calmar_ratio(equity_curve: np.ndarray, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
        """Calculate Calmar Ratio"""
        annual_return = PerformanceMetrics.annual_return(equity_curve, periods_per_year)
        max_dd = abs(PerformanceMetrics.maximum_drawdown(equity_curve))
        
        if max_dd < 0.0001 or np.isnan(max_dd):
            return 0.0
        
        if np.isnan(annual_return):
            return 0.0
        
        result = annual_return / max_dd
        return 0.0 if (np.isnan(result) or np.isinf(result)) else result
    
    @staticmethod
    def win_rate(trades: list) -> float:
        """Calculate win rate based on trade list"""
        if not trades:
            return 0.0
        
        # trades contém objetos Trade, não dicionários
        winning_trades = sum(1 for trade in trades if trade.pnl > 0)
        return (winning_trades / len(trades)) * 100
    
    @staticmethod
    def profit_factor(trades: list) -> float:
        """Calculate profit factor (gross profit / gross loss)"""
        if not trades:
            return 0.0
        
        # trades contém objetos Trade, não dicionários
        gross_profit = sum(trade.pnl for trade in trades if trade.pnl > 0)
        gross_loss = abs(sum(trade.pnl for trade in trades if trade.pnl < 0))
        
        if gross_loss == 0:
            return 0.0 if gross_profit == 0 else float('inf')
        
        return gross_profit / gross_loss
    
    @staticmethod
    def calculate_all_metrics(equity_curve: np.ndarray, trades: list = None) -> Dict:
        """Calculate all metrics at once"""
        metrics = {
            "total_return": PerformanceMetrics.total_return(equity_curve),
            "annual_return": PerformanceMetrics.annual_return(equity_curve),
            "volatility": PerformanceMetrics.volatility(equity_curve),
            "sharpe_ratio": PerformanceMetrics.sharpe_ratio(equity_curve),
            "max_drawdown": PerformanceMetrics.maximum_drawdown(equity_curve),
            "calmar_ratio": PerformanceMetrics.calmar_ratio(equity_curve),
        }
        
        if trades:
            metrics["win_rate"] = PerformanceMetrics.win_rate(trades)
            metrics["profit_factor"] = PerformanceMetrics.profit_factor(trades)
            metrics["total_trades"] = len(trades)
        
        return metrics
