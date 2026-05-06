import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.subplots as sp
from typing import Dict, List, Optional
from pathlib import Path


class Visualizer:
    
    OUTPUT_DIR = Path(__file__).parent.parent / "notebooks"
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    @staticmethod
    def plot_price_with_signals(result: Dict, save_path: Optional[str] = None) -> go.Figure:
        """Plot price chart with buy/sell signals"""
        df = result["dataframe"]
        signals = result["signals"]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df.index,
            y=df["close"],
            mode="lines",
            name="Price",
            line=dict(color="#1f77b4", width=2),
            hovertemplate="<b>%{x}</b><br>Price: $%{y:.2f}<extra></extra>"
        ))
        
        buy_signals = np.where(signals == 1)[0]
        if len(buy_signals) > 0:
            fig.add_trace(go.Scatter(
                x=buy_signals,
                y=df.iloc[buy_signals]["close"],
                mode="markers",
                name="Buy Signal",
                marker=dict(symbol="triangle-up", size=10, color="green"),
                hovertemplate="<b>Buy</b><br>Price: $%{y:.2f}<extra></extra>"
            ))
        
        sell_signals = np.where(signals == -1)[0]
        if len(sell_signals) > 0:
            fig.add_trace(go.Scatter(
                x=sell_signals,
                y=df.iloc[sell_signals]["close"],
                mode="markers",
                name="Sell Signal",
                marker=dict(symbol="triangle-down", size=10, color="red"),
                hovertemplate="<b>Sell</b><br>Price: $%{y:.2f}<extra></extra>"
            ))
        
        fig.update_layout(
            title=f"Price Chart with Signals - {result['strategy_name']}",
            xaxis_title="Date",
            yaxis_title="Price ($)",
            hovermode="x unified",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    @staticmethod
    def plot_equity_curve(results: List[Dict], save_path: Optional[str] = None) -> go.Figure:
        """Plot equity curves for multiple strategies"""
        fig = go.Figure()
        
        colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
        
        for idx, result in enumerate(results):
            equity = result["equity_curve"]
            strategy_name = result["strategy_name"]
            color = colors[idx % len(colors)]
            
            fig.add_trace(go.Scatter(
                x=np.arange(len(equity)),
                y=equity,
                mode="lines",
                name=strategy_name,
                line=dict(width=2, color=color),
                hovertemplate=f"<b>{strategy_name}</b><br>Bar: %{{x}}<br>Equity: $%{{y:.2f}}<extra></extra>"
            ))
        
        fig.update_layout(
            title="Equity Curves Comparison",
            xaxis_title="Trading Days",
            yaxis_title="Equity ($)",
            hovermode="x unified",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    @staticmethod
    def plot_metrics_comparison(results: List[Dict], metric: str = "sharpe_ratio",
                               save_path: Optional[str] = None) -> go.Figure:
        """Plot bar chart comparing a specific metric across strategies"""
        strategies = [r["strategy_name"] for r in results]
        values = [r["metrics"].get(metric, 0) for r in results]
        
        fig = go.Figure()
        
        colors = ["green" if v > 0 else "red" for v in values]
        
        fig.add_trace(go.Bar(
            x=strategies,
            y=values,
            marker=dict(color=colors),
            hovertemplate="<b>%{x}</b><br>" + metric + ": %{y:.4f}<extra></extra>"
        ))
        
        fig.update_layout(
            title=f"Strategy Comparison - {metric.replace('_', ' ').title()}",
            xaxis_title="Strategy",
            yaxis_title=metric.replace("_", " ").title(),
            hovermode="x",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    @staticmethod
    def plot_drawdown(result: Dict, save_path: Optional[str] = None) -> go.Figure:
        """Plot drawdown over time"""
        equity = result["equity_curve"]
        running_max = np.maximum.accumulate(equity)
        drawdown = ((equity - running_max) / running_max) * 100
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=np.arange(len(drawdown)),
            y=drawdown,
            fill="tozeroy",
            name="Drawdown",
            line=dict(color="darkred", width=1),
            fillcolor="rgba(220, 0, 0, 0.3)",
            hovertemplate="<b>Bar: %{x}</b><br>Drawdown: %{y:.2f}%<extra></extra>"
        ))
        
        fig.update_layout(
            title=f"Drawdown - {result['strategy_name']}",
            xaxis_title="Trading Days",
            yaxis_title="Drawdown (%)",
            hovermode="x",
            template="plotly_white",
            height=500
        )
        
        if save_path:
            fig.write_html(save_path)
        
        return fig
    
    @staticmethod
    def generate_all_plots(results: List[Dict], output_dir: Optional[str] = None):
        """Generate all plots and save to files"""
        if output_dir is None:
            output_dir = Visualizer.OUTPUT_DIR
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        for result in results:
            # Limpar nome da estratégia para ser válido em Windows
            strategy_name = result["strategy_name"].lower()
            # Remover parênteses e caracteres especiais
            strategy_name = strategy_name.replace('(', '').replace(')', '').replace('/', '_').replace(' ', '_')
            strategy_name = ''.join(c for c in strategy_name if c.isalnum() or c == '_')
            
            try:
                Visualizer.plot_price_with_signals(
                    result,
                    save_path=str(output_path / f"{strategy_name}_price_signals.html")
                )
            except Exception as e:
                print(f"Erro ao gerar gráfico de sinais para {strategy_name}: {e}")
            
            try:
                Visualizer.plot_drawdown(
                    result,
                    save_path=str(output_path / f"{strategy_name}_drawdown.html")
                )
            except Exception as e:
                print(f"Erro ao gerar gráfico de drawdown para {strategy_name}: {e}")
        
        try:
            Visualizer.plot_equity_curve(
                results,
                save_path=str(output_path / "equity_curves_comparison.html")
            )
        except Exception as e:
            print(f"Erro ao gerar comparação de equity curves: {e}")
        
        for metric in ["sharpe_ratio", "total_return", "max_drawdown"]:
            try:
                Visualizer.plot_metrics_comparison(
                    results,
                    metric=metric,
                    save_path=str(output_path / f"comparison_{metric}.html")
                )
            except Exception as e:
                print(f"Erro ao gerar comparação de {metric}: {e}")
        
        print(f"\nPlots generated at: {output_path}")
