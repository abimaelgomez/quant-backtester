import json
from pathlib import Path
from typing import Dict, List

import numpy as np


class DashboardGenerator:
    """Generate the standalone HTML dashboard used by the project."""

    @staticmethod
    def generate_dashboard(results: List[Dict], output_path: str = "notebooks/dashboard.html", asset_info: Dict = None):
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        dashboard_data = DashboardGenerator._prepare_dashboard_data(results, asset_info)
        html_content = DashboardGenerator._build_html(dashboard_data)
        output_path.write_text(html_content, encoding="utf-8")
        print(f"Dashboard generated at: {output_path}")
        return str(output_path)

    @staticmethod
    def _prepare_dashboard_data(results: List[Dict], asset_info: Dict = None) -> Dict:
        strategies = []
        charts = []

        for result in results:
            metrics = result.get("metrics", {})
            equity_curve = DashboardGenerator._to_float_list(result.get("equity_curve", []))
            df = result.get("dataframe")
            signals = np.asarray(result.get("signals", []))
            name = result.get("strategy_name", "Strategy")

            strategy_payload = {
                "name": name,
                "metrics": {
                    "total_return": float(metrics.get("total_return", 0)),
                    "annual_return": float(metrics.get("annual_return", 0)),
                    "sharpe_ratio": float(metrics.get("sharpe_ratio", 0)),
                    "max_drawdown": float(metrics.get("max_drawdown", 0)),
                    "calmar_ratio": float(metrics.get("calmar_ratio", 0)),
                    "volatility": float(metrics.get("volatility", 0)),
                    "win_rate": float(metrics.get("win_rate", 0)),
                    "profit_factor": float(metrics.get("profit_factor", 0)),
                    "total_trades": int(metrics.get("total_trades", 0)),
                },
                "equity_curve": equity_curve,
            }
            strategies.append(strategy_payload)

            if df is not None and "close" in df:
                close = DashboardGenerator._to_float_list(df["close"].values)
                x_values = list(range(len(close)))
                buy_points = [
                    {"x": int(i), "y": float(close[i])}
                    for i in np.where(signals == 1)[0]
                    if i < len(close)
                ]
                sell_points = [
                    {"x": int(i), "y": float(close[i])}
                    for i in np.where(signals == -1)[0]
                    if i < len(close)
                ]
                charts.append({
                    "id": DashboardGenerator._slug(f"{name} price"),
                    "title": f"Preço c/ Sinais — {name}",
                    "group": "signals",
                    "unit": "currency",
                    "type": "line",
                    "datasets": [
                        {"label": "Preço", "data": [{"x": x, "y": y} for x, y in zip(x_values, close)], "color": "#38bdf8", "kind": "line"},
                        {"label": "Compra", "data": buy_points, "color": "#22c55e", "kind": "marker-up"},
                        {"label": "Venda", "data": sell_points, "color": "#ef4444", "kind": "marker-down"},
                    ],
                })

            if equity_curve:
                running_max = np.maximum.accumulate(np.asarray(equity_curve, dtype=float))
                drawdown = ((np.asarray(equity_curve, dtype=float) - running_max) / running_max) * 100
                charts.append({
                    "id": DashboardGenerator._slug(f"{name} drawdown"),
                    "title": f"Queda — {name}",
                    "group": "drawdown",
                    "unit": "percent",
                    "type": "line",
                    "datasets": [{
                        "label": "Queda",
                        "data": [{"x": i, "y": float(v)} for i, v in enumerate(drawdown)],
                        "color": "#ef4444",
                        "kind": "line",
                    }],
                })

        charts.insert(0, {
            "id": "equity_curves",
            "title": "Evolução do Patrimônio",
            "group": "equity",
            "unit": "currency",
            "type": "line",
            "datasets": [
                {
                    "label": strategy["name"],
                    "data": [{"x": i, "y": y} for i, y in enumerate(strategy["equity_curve"])],
                    "color": color,
                    "kind": "line",
                }
                for strategy, color in zip(strategies, ["#6366f1", "#38bdf8", "#f59e0b", "#22c55e", "#8b5cf6"])
            ],
        })

        for metric, title, unit in [
            ("total_return", "Comparativo — Retorno Total", "percent"),
            ("sharpe_ratio", "Comparativo — Índice Sharpe", "ratio"),
            ("max_drawdown", "Comparativo — Queda Máxima", "percent"),
        ]:
            charts.append({
                "id": DashboardGenerator._slug(title),
                "title": title,
                "group": "comparison",
                "unit": unit,
                "type": "bar",
                "labels": [strategy["name"] for strategy in strategies],
                "data": [strategy["metrics"].get(metric, 0) for strategy in strategies],
            })

        # --- Asset info ---
        full_asset_info = {
            "ticker": "N/A", "name": "N/A",
            "current_price": 0, "price_change_pct": 0,
            "analysis_start": "", "analysis_end": "", "bars": 0,
        }
        if asset_info:
            full_asset_info.update(asset_info)
        if results:
            df0 = results[0].get("dataframe")
            if df0 is not None and "close" in df0.columns:
                cur = float(df0["close"].iloc[-1])
                ini = float(df0["close"].iloc[0])
                full_asset_info["current_price"] = cur
                full_asset_info["price_change_pct"] = ((cur - ini) / ini * 100) if ini else 0
                full_asset_info["bars"] = len(df0)
                if "date" in df0.columns:
                    full_asset_info["analysis_start"] = str(df0["date"].iloc[0])[:10]
                    full_asset_info["analysis_end"] = str(df0["date"].iloc[-1])[:10]

        plotly_charts = []
        try:
            from visualizer import Visualizer
            dark = dict(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(15,23,42,0.55)",
                font=dict(color="#cbd5e1"),
                xaxis=dict(gridcolor="rgba(55,65,81,0.34)", color="#94a3b8"),
                yaxis=dict(gridcolor="rgba(55,65,81,0.34)", color="#94a3b8"),
                legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#cbd5e1")),
                height=None,
                autosize=True,
                margin=dict(l=48, r=16, t=36, b=40),
            )
            fig_eq = Visualizer.plot_equity_curve(results)
            fig_eq.update_layout(**dark)
            plotly_charts.append({
                "id": "plotly_equity_curves",
                "title": "Evolução do Patrimônio — Detalhe Interativo",
                "figure": DashboardGenerator._fig_to_plain_dict(fig_eq)
            })
            for result in results:
                slug = DashboardGenerator._slug(result.get("strategy_name", "strategy"))
                try:
                    fig_p = Visualizer.plot_price_with_signals(result)
                    fig_p.update_layout(**dark)
                    plotly_charts.append({
                        "id": f"plotly_{slug}_price",
                        "title": f"Preço + Sinais — {result['strategy_name']}",
                        "figure": DashboardGenerator._fig_to_plain_dict(fig_p)
                    })
                except Exception:
                    pass
                try:
                    fig_d = Visualizer.plot_drawdown(result)
                    fig_d.update_layout(**dark)
                    plotly_charts.append({
                        "id": f"plotly_{slug}_drawdown",
                        "title": f"Queda — {result['strategy_name']}",
                        "figure": DashboardGenerator._fig_to_plain_dict(fig_d)
                    })
                except Exception:
                    pass
        except Exception as e:
            print(f"Plotly charts skipped: {e}")

        return {"strategies": strategies, "charts": charts, "plotly_charts": plotly_charts, "asset_info": full_asset_info}

    @staticmethod
    def _fig_to_plain_dict(fig) -> Dict:
        """Convert Plotly figure to a plain JSON-serializable dict.

        Plotly 6.x serialises numeric arrays as binary objects
        ({"dtype": "f8", "bdata": "..."}) which Plotly.js < 3.x cannot decode.
        We walk the entire tree and decode those binary blobs back to plain
        Python lists so that Plotly.js 2.x can render the charts.
        """
        import base64, struct

        _DTYPE_MAP = {
            "i1": ("b", 1), "i2": ("h", 2), "i4": ("i", 4), "i8": ("q", 8),
            "u1": ("B", 1), "u2": ("H", 2), "u4": ("I", 4), "u8": ("Q", 8),
            "f4": ("f", 4), "f8": ("d", 8),
        }

        def _decode_binary(obj):
            fmt_char, size = _DTYPE_MAP[obj["dtype"]]
            raw = base64.b64decode(obj["bdata"])
            count = len(raw) // size
            return list(struct.unpack(f"<{count}{fmt_char}", raw))

        def _convert(obj):
            if isinstance(obj, dict):
                if "dtype" in obj and "bdata" in obj:
                    return _decode_binary(obj)
                return {k: _convert(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [_convert(v) for v in obj]
            if hasattr(obj, "tolist"):
                return obj.tolist()
            if isinstance(obj, np.integer):
                return int(obj)
            if isinstance(obj, np.floating):
                return float(obj)
            return obj

        return _convert(fig.to_dict())

    @staticmethod
    def _to_float_list(values) -> List[float]:
        if hasattr(values, "tolist"):
            values = values.tolist()
        return [float(value) for value in values]

    @staticmethod
    def _slug(value: str) -> str:
        return "".join(ch.lower() if ch.isalnum() else "_" for ch in value).strip("_")

    @staticmethod
    def _build_html(dashboard_data: Dict) -> str:
        payload = json.dumps(dashboard_data, ensure_ascii=False)
        return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>QuantBackTester Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@3.9.1/dist/chart.min.js"></script>
<script src="https://cdn.plot.ly/plotly-2.26.0.min.js"></script>
<script src="https://unpkg.com/lucide@latest/dist/umd/lucide.min.js"></script>
<style>
:root{{--bg:#0f172a;--bg2:#111827;--card:#1f2937;--border:#374151;--text:#f8fafc;--muted:#94a3b8;--soft:#cbd5e1;--primary:#6366f1;--success:#22c55e;--danger:#ef4444;--warning:#f59e0b;--info:#38bdf8;--shadow:0 24px 80px rgba(0,0,0,.36);--ease:cubic-bezier(.4,0,.2,1)}}*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;background:#0f172a;color:var(--text);font-family:Inter,system-ui,sans-serif;overflow-x:hidden}}button,input{{font:inherit}}button{{cursor:pointer}}a{{color:inherit;text-decoration:none}}.app-shell{{min-height:100vh;background:radial-gradient(circle at 15% 0%,rgba(99,102,241,.14),transparent 28%),radial-gradient(circle at 84% 18%,rgba(56,189,248,.1),transparent 24%),var(--bg)}}.sidebar{{position:fixed;inset:0 auto 0 0;width:264px;background:linear-gradient(180deg,rgba(17,24,39,.94),rgba(15,23,42,.94));border-right:1px solid var(--border);backdrop-filter:blur(18px);z-index:30;display:flex;flex-direction:column;transition:width .24s var(--ease),transform .24s var(--ease)}}.sidebar.collapsed{{width:84px}}.brand{{height:72px;display:flex;align-items:center;gap:12px;padding:0 18px;border-bottom:1px solid rgba(55,65,81,.72)}}.brand-mark{{width:40px;height:40px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,var(--primary),#8b5cf6);font-weight:900}}.brand-title{{font-weight:900}}.brand-subtitle,.nav-section,.profile-role,.kpi-note,.data-meta,.board-header p{{color:var(--muted);font-size:12px}}.sidebar.collapsed .brand-text,.sidebar.collapsed .nav-label,.sidebar.collapsed .nav-section,.sidebar.collapsed .sidebar-foot{{display:none}}.nav{{padding:18px 12px;display:flex;flex-direction:column;gap:6px}}.nav-section{{padding:12px 12px 6px;font-weight:800;text-transform:uppercase}}.nav-item{{height:44px;border-radius:14px;display:flex;align-items:center;gap:12px;padding:0 12px;color:var(--muted);border:1px solid transparent;transition:.2s var(--ease)}}.nav-item:hover,.nav-item.active{{background:linear-gradient(135deg,rgba(99,102,241,.24),rgba(56,189,248,.09));border-color:rgba(99,102,241,.5);color:#eef2ff}}.nav-item i{{width:18px}}.sidebar-foot{{margin-top:auto;padding:14px 16px 18px}}.risk-pill{{display:flex;justify-content:space-between;border:1px solid var(--border);background:rgba(31,41,55,.58);border-radius:14px;padding:12px;color:var(--muted);font-size:12px}}.topbar{{position:fixed;left:264px;right:0;top:0;height:72px;background:rgba(15,23,42,.76);border-bottom:1px solid var(--border);backdrop-filter:blur(18px);z-index:20;display:flex;align-items:center;gap:16px;padding:0 24px;transition:left .24s var(--ease)}}.sidebar.collapsed~.topbar{{left:84px}}.main{{margin-left:264px;padding:96px 24px 28px;transition:margin-left .24s var(--ease)}}.sidebar.collapsed~.topbar~.main{{margin-left:84px}}.icon-button,.mini-chart-link{{width:40px;height:40px;border-radius:14px;border:1px solid var(--border);background:rgba(31,41,55,.72);color:var(--soft);display:grid;place-items:center}}.top-search{{height:42px;min-width:260px;max-width:420px;flex:1;display:flex;align-items:center;gap:10px;border:1px solid var(--border);background:rgba(17,24,39,.8);border-radius:14px;padding:0 13px}}.top-search input{{width:100%;border:0;outline:0;background:transparent;color:var(--text)}}.periods,.value-toggle,.board-tabs{{display:flex;align-items:center;gap:4px;border:1px solid var(--border);background:rgba(31,41,55,.72);border-radius:14px;padding:4px}}.periods button,.value-toggle button,.board-filter{{border:0;background:transparent;color:var(--muted);border-radius:10px;height:32px;min-width:42px;padding:0 10px;font-size:12px;font-weight:900}}.periods button.active,.value-toggle button.active,.board-filter.active{{background:var(--primary);color:white}}.quick-chip{{height:42px;display:flex;align-items:center;gap:8px;padding:0 12px;border-radius:14px;border:1px solid var(--border);background:rgba(31,41,55,.62);font-size:12px;font-weight:800}}.profile{{display:flex;align-items:center;gap:10px;border-left:1px solid var(--border);padding-left:14px}}.avatar{{width:38px;height:38px;border-radius:14px;background:linear-gradient(135deg,#38bdf8,#6366f1);display:grid;place-items:center;font-weight:900}}.hero-grid{{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(280px,.45fr);gap:18px}}.panel{{position:relative;border:1px solid var(--border);background:linear-gradient(180deg,rgba(31,41,55,.78),rgba(17,24,39,.76));border-radius:20px;box-shadow:var(--shadow);overflow:hidden}}.panel-inner{{position:relative;padding:20px}}.page-kicker{{color:var(--info);font-size:12px;font-weight:900;text-transform:uppercase}}.page-title{{font-size:clamp(24px,3vw,42px);line-height:1.04;margin:8px 0;font-weight:900}}.page-subtitle{{margin:0;color:var(--muted);font-size:14px}}.filter-row{{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}}.filter-chip{{border:1px solid var(--border);background:rgba(15,23,42,.62);color:var(--soft);height:34px;border-radius:999px;padding:0 12px;font-size:12px;font-weight:900}}.filter-chip.active{{background:rgba(99,102,241,.22);color:white;border-color:var(--primary)}}.chart-wrap{{height:min(58vh,560px);min-height:410px;margin-top:14px;border-radius:16px;background:rgba(15,23,42,.55);border:1px solid rgba(55,65,81,.62);padding:14px}}canvas{{width:100%!important;height:100%!important}}.kpi-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}.kpi,.data-card,.mini-chart-card{{border:1px solid var(--border);background:rgba(15,23,42,.44);border-radius:18px;padding:14px}}.kpi-value{{font-size:24px;font-weight:900;margin-top:10px}}.positive{{color:var(--success)}}.negative{{color:var(--danger)}}.warning{{color:var(--warning)}}.info{{color:var(--info)}}.content-grid{{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:18px;margin-top:18px}}.tabs{{display:flex;gap:8px;border-bottom:1px solid var(--border);padding:0 20px}}.tab-btn{{height:50px;border:0;background:transparent;color:var(--muted);font-weight:900}}.tab-btn.active{{color:white}}.tab-pane{{display:none}}.tab-pane.active{{display:block}}.metric-table{{width:100%;border-collapse:separate;border-spacing:0 8px}}.metric-table th{{color:#64748b;text-align:left;font-size:11px;text-transform:uppercase}}.metric-table td{{background:rgba(15,23,42,.46);padding:13px 12px;font-size:13px}}.data-list{{display:grid;gap:10px}}.data-card{{display:flex;align-items:center;justify-content:space-between;gap:14px}}.data-name{{font-weight:850}}.chart-board{{margin-top:18px}}.board-header{{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;margin-bottom:18px}}.board-header h2{{font-size:24px;margin:8px 0;font-weight:900}}.mini-chart-grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}.mini-chart-card.wide{{grid-column:span 2}}.mini-chart-head{{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:10px}}.mini-chart-head h3{{margin:5px 0 0;font-size:14px;line-height:1.25}}.mini-chart-wrap{{height:238px;border:1px solid rgba(55,65,81,.5);border-radius:14px;padding:10px;background:rgba(15,23,42,.52)}}.hidden{{display:none!important}}.empty-state{{display:none;text-align:center;color:var(--muted);padding:32px;border:1px dashed var(--border);border-radius:18px}}.empty-state.show{{display:block}}.mob-btn{{display:none;width:40px;height:40px;border-radius:14px;border:1px solid var(--border);background:rgba(31,41,55,.72);color:var(--soft);place-items:center}}.mob-drawer{{display:none;position:fixed;top:72px;left:0;right:0;background:rgba(17,24,39,.97);border-bottom:1px solid var(--border);backdrop-filter:blur(18px);z-index:19;padding:14px 16px;gap:10px;flex-direction:column}}.mob-drawer.open{{display:flex}}.mob-row{{display:flex;gap:8px;align-items:center;width:100%}}.sidebar-close{{display:none;position:absolute;top:16px;right:16px;width:36px;height:36px;border-radius:10px;border:1px solid var(--border);background:rgba(31,41,55,.72);color:var(--soft);place-items:center;cursor:pointer;z-index:1}}.sidebar-overlay{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:29;cursor:pointer}}.sidebar-overlay.open{{display:block}}.chart-modal{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.75);z-index:50;place-items:center;padding:16px}}.chart-modal.open{{display:grid}}.chart-modal-box{{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:20px;width:min(94vw,1100px);max-height:90vh;display:flex;flex-direction:column;gap:14px}}.chart-modal-head{{display:flex;align-items:center;justify-content:space-between;gap:12px}}.chart-modal-head h3{{margin:0;font-size:18px;font-weight:900}}.chart-modal-wrap{{flex:1;min-height:420px;border-radius:14px;background:rgba(15,23,42,.55);border:1px solid rgba(55,65,81,.62);padding:12px}}.plotly-grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:18px}}.plotly-card{{border:1px solid var(--border);background:rgba(15,23,42,.44);border-radius:18px;padding:16px;overflow:hidden}}.plotly-card-title{{font-size:11px;font-weight:900;color:var(--muted);text-transform:uppercase;margin-bottom:8px}}.plotly-wrap{{height:420px;min-height:220px;border-radius:12px;overflow:hidden}}.asset-banner{{display:flex;align-items:center;gap:20px;padding:16px 22px;border:1px solid rgba(99,102,241,.35);background:linear-gradient(135deg,rgba(99,102,241,.09),rgba(56,189,248,.05));border-radius:18px;margin-bottom:18px;flex-wrap:wrap}}.asset-ticker{{font-size:22px;font-weight:900;color:var(--primary);line-height:1}}.asset-name{{color:var(--muted);font-size:12px;margin-top:3px}}.asset-divider{{width:1px;height:34px;background:var(--border);flex-shrink:0}}.asset-item{{display:flex;flex-direction:column;gap:3px}}.asset-item-label{{font-size:10px;font-weight:800;text-transform:uppercase;color:var(--muted);letter-spacing:.06em}}.asset-item-value{{font-size:15px;font-weight:900}}@media(max-width:640px){{.asset-banner{{gap:12px;padding:12px 14px}}.asset-divider{{display:none}}}}@media(max-width:860px){{.plotly-grid{{grid-template-columns:1fr}}.plotly-wrap{{height:300px}}}}@media(max-width:480px){{.plotly-wrap{{height:240px}}}}@media(max-width:1180px){{.hero-grid,.content-grid{{grid-template-columns:1fr}}.mini-chart-grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:860px){{.sidebar{{transform:translateX(-100%)}}.sidebar.open{{transform:translateX(0)}}.topbar{{left:0;padding:0 12px}}.main{{margin-left:0;padding:88px 12px 20px}}.topbar .periods,.profile-role{{display:none}}.topbar .top-search,.topbar .value-toggle,.topbar .quick-chip,.topbar .profile{{display:none!important}}.mob-btn{{display:grid!important}}.sidebar-close{{display:grid!important}}}}@media(max-width:640px){{.mini-chart-grid,.kpi-grid{{grid-template-columns:1fr}}.mini-chart-card.wide{{grid-column:span 1}}.profile{{display:none}}.chart-wrap{{min-height:320px}}}}.js-plotly-plot .modebar-container{{display:none!important;}}
</style>
</head>
<body>
<div class="app-shell">
<aside class="sidebar"><a class="brand" href="dashboard.html"><div class="brand-mark">QB</div><div class="brand-text"><div class="brand-title">QuantBackTester</div><div class="brand-subtitle">Trading Intelligence</div></div></a><nav class="nav"><div class="nav-section">Workspace</div><a class="nav-item active" href="dashboard.html"><i data-lucide="layout-dashboard"></i><span class="nav-label">Dashboard</span></a><a class="nav-item" href="#charts"><i data-lucide="candlestick-chart"></i><span class="nav-label">Estratégias</span></a><a class="nav-item" href="#metrics"><i data-lucide="chart-no-axes-combined"></i><span class="nav-label">Análise</span></a><a class="nav-item" href="#settings"><i data-lucide="info"></i><span class="nav-label">Informações</span></a><a class="nav-item" href="#plotly-section"><i data-lucide="chart-line"></i><span class="nav-label">Interativos</span></a></nav><div class="sidebar-foot"><div class="risk-pill"><span>Regime</span><strong class="info">Risk-on</strong></div></div><button class="sidebar-close" onclick="closeSidebar()" aria-label="Fechar menu"><i data-lucide="x"></i></button></aside>
<div class="sidebar-overlay" id="sidebarOverlay" onclick="closeSidebar()"></div>
<header class="topbar"><button class="icon-button" onclick="toggleSidebar()" aria-label="Alternar menu"><i data-lucide="panel-left"></i></button><label class="top-search"><i data-lucide="search"></i><input id="globalSearch" type="search" placeholder="Buscar estratégia, métrica ou ativo..."></label><div class="periods"><button data-period class="active" onclick="setPeriod(this,'1W')">1S</button><button data-period onclick="setPeriod(this,'1M')">1M</button><button data-period onclick="setPeriod(this,'3M')">3M</button><button data-period onclick="setPeriod(this,'6M')">6M</button><button data-period onclick="setPeriod(this,'1Y')">1A</button></div><div class="value-toggle"><button data-mode class="active" onclick="setValueMode(this,'percent')">%</button><button data-mode onclick="setValueMode(this,'absolute')">$</button></div><div class="profile"><div class="avatar">QB</div><div><div class="profile-name" id="topbarTicker">Ativo</div><div class="profile-role">Backtesting</div></div></div><button class="mob-btn" onclick="toggleMobileMenu()" aria-label="Menu"><i data-lucide="menu"></i></button></header>
<div class="mob-drawer" id="mobDrawer"><label class="top-search" style="max-width:100%;flex:1"><i data-lucide="search"></i><input type="search" placeholder="Buscar estratégia..." oninput="document.getElementById('globalSearch').value=this.value;applySearch()"></label><div class="mob-row"><div class="periods"><button data-period class="active" onclick="setPeriod(this,'1W')">1S</button><button data-period onclick="setPeriod(this,'1M')">1M</button><button data-period onclick="setPeriod(this,'3M')">3M</button><button data-period onclick="setPeriod(this,'6M')">6M</button><button data-period onclick="setPeriod(this,'1Y')">1A</button></div><div class="value-toggle"><button data-mode class="active" onclick="setValueMode(this,'percent')">%</button><button data-mode onclick="setValueMode(this,'absolute')">$</button></div></div></div>
<main class="main">
<div id="assetBanner" class="asset-banner"></div>
<section class="hero-grid"><article class="panel"><div class="panel-inner"><div class="page-kicker">Análise Quantitativa</div><h1 class="page-title" id="pageTitle">Dashboard de Backtesting</h1><p class="page-subtitle" id="pageSubtitle">Curvas de patrimônio, risco, sinais e comparação entre estratégias.</p><div class="filter-row" id="strategyFilters"></div><div class="chart-wrap"><canvas id="mainChart"></canvas></div></div></article><aside class="panel"><div class="panel-inner"><div class="page-kicker">Resumo</div><div class="kpi-grid" id="kpiGrid"></div></div></aside></section>
<section class="content-grid" id="metrics"><article class="panel"><div class="tabs"><button class="tab-btn active" onclick="switchTab(this,'overview')">Métricas</button><button class="tab-btn" onclick="switchTab(this,'risk')">Risco</button><button class="tab-btn" onclick="switchTab(this,'data')">Dados</button></div><div class="panel-inner"><div id="overview" class="tab-pane active"><table class="metric-table"><thead><tr><th>Estratégia</th><th>Retorno</th><th>Sharpe</th><th>Queda Máx.</th><th>Operações</th></tr></thead><tbody id="metricsRows"></tbody></table></div><div id="risk" class="tab-pane"><div class="chart-wrap" style="height:340px;min-height:300px"><canvas id="riskChart"></canvas></div></div><div id="data" class="tab-pane"><div class="data-list" id="strategyCards"></div><div class="empty-state">Nenhum resultado encontrado.</div></div></div></article><aside class="panel"><div class="panel-inner"><div class="page-kicker">Ranking</div><div class="data-list" id="rankingCards"></div></div></aside></section>
<section class="chart-board panel" id="charts"><div class="panel-inner"><div class="board-header"><div><div class="page-kicker">Biblioteca de Gráficos</div><h2>Todos os Gráficos</h2><p>Use os filtros para navegar por patrimônio, comparações, sinais e quedas.</p></div><div class="board-tabs"><button class="board-filter active" onclick="filterChartBoard(this,'all')">Todos</button><button class="board-filter" onclick="filterChartBoard(this,'equity')">Patrimônio</button><button class="board-filter" onclick="filterChartBoard(this,'comparison')">Comparações</button><button class="board-filter" onclick="filterChartBoard(this,'signals')">Sinais</button><button class="board-filter" onclick="filterChartBoard(this,'drawdown')">Quedas</button></div></div><div class="mini-chart-grid" id="chartGrid"></div><div class="empty-state" id="chartBoardEmpty">Nenhum gráfico encontrado.</div></div></section>
<section class="panel" id="settings" style="margin-top:18px"><div class="panel-inner"><div class="page-kicker">Informações da Sessão</div><div class="data-list"><div class="data-card"><div><div class="data-name">Período ativo</div><div class="data-meta">Controla a janela de tempo exibida nos gráficos.</div></div><strong id="activePeriod">1S</strong></div><div class="data-card"><div><div class="data-name">Modo de Exibição</div><div class="data-meta">Exibe valores em percentual ou em moeda.</div></div><strong id="activeMode">%</strong></div></div></div></section>
<section class="panel" id="plotly-section" style="margin-top:18px"><div class="panel-inner"><div class="page-kicker">Gráficos Interativos</div><h2 style="font-size:24px;margin:8px 0 4px;font-weight:900">Análise Detalhada</h2><p style="color:var(--muted);font-size:14px;margin:0 0 4px">Zoom, pan e hover nativos — arraste para ampliar uma região do gráfico.</p><div class="plotly-grid" id="plotlyGrid"></div></div></section>
</main>
<div class="chart-modal" id="chartModal" onclick="closeChartModal()"><div class="chart-modal-box" onclick="event.stopPropagation()"><div class="chart-modal-head"><h3 id="chartModalTitle"></h3><button class="icon-button" onclick="closeChartModal()"><i data-lucide="x"></i></button></div><div class="chart-modal-wrap"><canvas id="chartModalCanvas"></canvas></div></div></div>
</div>
<script>
const dashboardData = {payload};
const strategiesData = dashboardData.strategies;
const dashboardCharts = dashboardData.charts;
const assetInfo = dashboardData.asset_info || {{}};
const groupLabels = {{"equity":"Patrimônio","signals":"Sinais","drawdown":"Queda","comparison":"Comparativo"}};
const periodWindows = {{"1W":5,"1M":21,"3M":63,"6M":126,"1Y":252}};
const currency = new Intl.NumberFormat("pt-BR",{{style:"currency",currency:"USD",maximumFractionDigits:2}});
let currentMode="percent";let mainChart;let riskChart;let modalChartInstance=null;const chartInstances=[];
function formatValue(value,unit){{if(currentMode==="absolute"&&unit!=="ratio")return currency.format(value);if(unit==="currency")return currency.format(value);if(unit==="ratio")return Number(value).toFixed(2);return Number(value).toFixed(2)+"%";}}
function createGradient(ctx,color){{const g=ctx.createLinearGradient(0,0,0,420);g.addColorStop(0,color+"55");g.addColorStop(.55,color+"16");g.addColorStop(1,color+"00");return g;}}
function chartOptions(unit,compact=false){{return{{responsive:true,maintainAspectRatio:false,animation:{{duration:650,easing:"easeInOutQuart"}},interaction:{{mode:"index",intersect:false}},plugins:{{legend:{{position:compact?"bottom":"top",labels:{{color:"#cbd5e1",usePointStyle:true,font:{{size:compact?10:12,weight:"700"}}}}}},tooltip:{{backgroundColor:"rgba(15,23,42,.96)",titleColor:"#fff",bodyColor:"#cbd5e1",borderColor:"rgba(99,102,241,.7)",borderWidth:1,padding:12,callbacks:{{label:(ctx)=>" "+ctx.dataset.label+": "+formatValue(ctx.parsed.y,unit)}}}}}},scales:{{x:{{type:"linear",grid:{{color:"rgba(55,65,81,.28)"}},ticks:{{color:"#94a3b8",display:!compact,maxTicksLimit:compact?5:9}}}},y:{{grid:{{color:"rgba(55,65,81,.34)"}},ticks:{{color:"#94a3b8",maxTicksLimit:compact?5:8,callback:(value)=>formatValue(value,unit)}}}}}}}};}}
function rememberChartData(chart){{if(!chart||chart.$fullData)return;chart.$fullData={{labels:Array.isArray(chart.data.labels)?chart.data.labels.slice():null,datasets:chart.data.datasets.map(ds=>Array.isArray(ds.data)?ds.data.slice():[])}};}}
function applyPeriodToChart(chart,period){{if(!chart||chart.config.type==="bar")return;rememberChartData(chart);const n=periodWindows[period]||252;chart.data.datasets.forEach((ds,i)=>{{const source=chart.$fullData.datasets[i]||[];ds.data=source.slice(Math.max(0,source.length-n));}});if(chart.$fullData.labels)chart.data.labels=chart.$fullData.labels.slice(Math.max(0,chart.$fullData.labels.length-n));chart.update();}}
function allCharts(){{return[mainChart,riskChart,...chartInstances].filter(Boolean);}}
function setPeriod(btn,period){{document.querySelectorAll("[data-period]").forEach(x=>x.classList.remove("active"));btn.classList.add("active");document.getElementById("activePeriod").textContent=period;allCharts().forEach(chart=>applyPeriodToChart(chart,period));document.getElementById("mobDrawer").classList.remove("open");}}
function setValueMode(btn,mode){{currentMode=mode;document.querySelectorAll("[data-mode]").forEach(x=>x.classList.remove("active"));btn.classList.add("active");document.getElementById("activeMode").textContent=mode==="absolute"?"$":"%";allCharts().forEach(chart=>chart.update());}}
function closeSidebar(){{document.querySelector(".sidebar").classList.remove("open");document.getElementById("sidebarOverlay").classList.remove("open");document.body.style.overflow="";setTimeout(()=>allCharts().forEach(c=>c.resize()),240);}}
function openChartModal(chartId){{const chart=dashboardCharts.find(c=>c.id===chartId);if(!chart)return;document.getElementById("chartModalTitle").textContent=chart.title;document.getElementById("chartModal").classList.add("open");document.body.style.overflow="hidden";if(modalChartInstance){{modalChartInstance.destroy();modalChartInstance=null;}}modalChartInstance=renderDatasetChart(document.getElementById("chartModalCanvas"),chart,false);if(window.lucide)lucide.createIcons();}}
function closeChartModal(){{document.getElementById("chartModal").classList.remove("open");document.body.style.overflow="";if(modalChartInstance){{modalChartInstance.destroy();modalChartInstance=null;}}}}
function toggleSidebar(){{const sidebar=document.querySelector(".sidebar");if(matchMedia("(max-width:860px)").matches){{sidebar.classList.toggle("open");const isOpen=sidebar.classList.contains("open");document.getElementById("sidebarOverlay").classList.toggle("open",isOpen);document.body.style.overflow=isOpen?"hidden":"";}}else sidebar.classList.toggle("collapsed");setTimeout(()=>allCharts().forEach(c=>c.resize()),240);}}
function switchTab(btn,id){{document.querySelectorAll(".tab-btn").forEach(x=>x.classList.remove("active"));document.querySelectorAll(".tab-pane").forEach(x=>x.classList.remove("active"));btn.classList.add("active");document.getElementById(id).classList.add("active");setTimeout(()=>allCharts().forEach(c=>c.resize()),80);}}
function applySearch(){{const q=document.getElementById("globalSearch").value.toLowerCase().trim();let visible=0;document.querySelectorAll("[data-searchable]").forEach(el=>{{const show=el.dataset.searchable.toLowerCase().includes(q);el.classList.toggle("hidden",!show);if(show)visible++;}});document.querySelectorAll(".empty-state").forEach(el=>el.classList.toggle("show",visible===0&&q.length>0));setTimeout(()=>allCharts().forEach(c=>c.resize()),80);}}
function filterMainChart(btn,label){{document.querySelectorAll(".filter-chip").forEach(x=>x.classList.remove("active"));btn.classList.add("active");mainChart.data.datasets.forEach(ds=>ds.hidden=label!=="all"&&ds.label!==label);mainChart.update();}}
function filterChartBoard(btn,group){{document.querySelectorAll(".board-filter").forEach(x=>x.classList.remove("active"));btn.classList.add("active");let visible=0;document.querySelectorAll(".mini-chart-card").forEach(card=>{{const show=group==="all"||card.dataset.chartGroup===group;card.classList.toggle("hidden",!show);if(show)visible++;}});document.getElementById("chartBoardEmpty").classList.toggle("show",visible===0);setTimeout(()=>allCharts().forEach(c=>c.resize()),80);}}
function renderDatasetChart(canvas,chart,compact=false){{const ctx=canvas.getContext("2d");if(chart.type==="bar"){{const _o=chartOptions(chart.unit,compact);_o.scales.x.type="category";return new Chart(ctx,{{type:"bar",data:{{labels:chart.labels,datasets:[{{label:chart.title,data:chart.data,backgroundColor:chart.data.map(v=>v>=0?"rgba(34,197,94,.78)":"rgba(239,68,68,.78)"),borderRadius:8,borderSkipped:false}}]}},options:_o}});}}return new Chart(ctx,{{type:"line",data:{{datasets:chart.datasets.map(ds=>{{const marker=ds.kind&&ds.kind.startsWith("marker");return{{label:ds.label,data:ds.data,borderColor:ds.color,backgroundColor:marker?"transparent":createGradient(ctx,ds.color),borderWidth:marker?0:compact?2.2:3,showLine:!marker,pointRadius:marker?4:0,pointHoverRadius:marker?7:5,pointStyle:ds.kind==="marker-up"||ds.kind==="marker-down"?"triangle":"circle",pointRotation:ds.kind==="marker-down"?180:0,pointBackgroundColor:ds.color,pointBorderColor:"#0f172a",pointBorderWidth:1.5,tension:.36,fill:!marker}};}})}},options:chartOptions(chart.unit,compact)}});}}
function renderAssetBanner(){{
  if(!assetInfo||!assetInfo.ticker||assetInfo.ticker==="N/A")return;
  const sign=assetInfo.price_change_pct>=0?"+":"";
  const cls=assetInfo.price_change_pct>=0?"positive":"negative";
  const fmtDate=d=>d?d.split("-").reverse().join("/"):"—";
  const fmtPrice=v=>v>=100?currency.format(v):"$"+Number(v).toFixed(4);
  document.getElementById("assetBanner").innerHTML=
    `<div><div class="asset-ticker">${{assetInfo.ticker}}</div><div class="asset-name">${{assetInfo.name}}</div></div>`+
    `<div class="asset-divider"></div>`+
    `<div class="asset-item"><div class="asset-item-label">Preço Atual</div><div class="asset-item-value">${{fmtPrice(assetInfo.current_price)}}</div></div>`+
    `<div class="asset-divider"></div>`+
    `<div class="asset-item"><div class="asset-item-label">Variação no Período</div><div class="asset-item-value ${{cls}}">${{sign}}${{assetInfo.price_change_pct.toFixed(2)}}%</div></div>`+
    `<div class="asset-divider"></div>`+
    `<div class="asset-item"><div class="asset-item-label">Período Analisado</div><div class="asset-item-value">${{fmtDate(assetInfo.analysis_start)}} → ${{fmtDate(assetInfo.analysis_end)}}</div></div>`+
    `<div class="asset-divider"></div>`+
    `<div class="asset-item"><div class="asset-item-label">Pregões</div><div class="asset-item-value">${{assetInfo.bars}} dias úteis</div></div>`;
  document.getElementById("pageTitle").textContent="Backtesting — "+assetInfo.ticker;
  document.getElementById("pageSubtitle").textContent=assetInfo.name+" · Análise de estratégias quantitativas nos últimos 12 meses";
  document.getElementById("topbarTicker").textContent=assetInfo.ticker;
}}
function renderDashboard(){{
  const best=strategiesData.reduce((a,b)=>a.metrics.total_return>b.metrics.total_return?a:b,strategiesData[0]);
  const worst=strategiesData.reduce((a,b)=>a.metrics.max_drawdown<b.metrics.max_drawdown?a:b,strategiesData[0]);
  const avgSharpe=strategiesData.reduce((s,x)=>s+x.metrics.sharpe_ratio,0)/Math.max(strategiesData.length,1);
  const trades=strategiesData.reduce((s,x)=>s+x.metrics.total_trades,0);
  const priceKpi=assetInfo.current_price>0?`<div class="kpi"><div class="kpi-label">Preço Atual</div><div class="kpi-value info">${{assetInfo.current_price>=100?currency.format(assetInfo.current_price):"$"+assetInfo.current_price.toFixed(4)}}</div><div class="kpi-note">${{assetInfo.ticker}}</div></div>`:"";
  document.getElementById("kpiGrid").innerHTML=priceKpi+`<div class="kpi"><div class="kpi-label">Melhor Retorno</div><div class="kpi-value positive">${{best.metrics.total_return.toFixed(2)}}%</div><div class="kpi-note">${{best.name}}</div></div><div class="kpi"><div class="kpi-label">Sharpe Médio</div><div class="kpi-value info">${{avgSharpe.toFixed(2)}}</div><div class="kpi-note">Ajustado ao risco</div></div><div class="kpi"><div class="kpi-label">Maior Queda</div><div class="kpi-value negative">${{worst.metrics.max_drawdown.toFixed(2)}}%</div><div class="kpi-note">${{worst.name}}</div></div><div class="kpi"><div class="kpi-label">Operações</div><div class="kpi-value warning">${{trades}}</div><div class="kpi-note">Negociações simuladas</div></div>`;
  document.getElementById("strategyFilters").innerHTML=`<button class="filter-chip active" onclick="filterMainChart(this,'all')">Todas</button>`+strategiesData.map(s=>`<button class="filter-chip" onclick="filterMainChart(this,'${{s.name.replace(/'/g,"&#39;")}}')">${{s.name}}</button>`).join("");
  document.getElementById("metricsRows").innerHTML=strategiesData.map(s=>`<tr data-searchable="${{s.name}}"><td>${{s.name}}</td><td class="${{s.metrics.total_return>=0?"positive":"negative"}}">${{s.metrics.total_return.toFixed(2)}}%</td><td>${{s.metrics.sharpe_ratio.toFixed(2)}}</td><td class="negative">${{s.metrics.max_drawdown.toFixed(2)}}%</td><td>${{s.metrics.total_trades}}</td></tr>`).join("");
  document.getElementById("strategyCards").innerHTML=strategiesData.map(s=>`<div class="data-card" data-searchable="${{s.name}}"><div><div class="data-name">${{s.name}}</div><div class="data-meta">Taxa de acerto ${{s.metrics.win_rate.toFixed(2)}}% · Fator de lucro ${{s.metrics.profit_factor.toFixed(2)}}</div></div><strong class="${{s.metrics.total_return>=0?"positive":"negative"}}">${{s.metrics.total_return.toFixed(2)}}%</strong></div>`).join("");
  document.getElementById("rankingCards").innerHTML=strategiesData.slice().sort((a,b)=>b.metrics.sharpe_ratio-a.metrics.sharpe_ratio).map(s=>`<div class="data-card" data-searchable="${{s.name}}"><div><div class="data-name">${{s.name}}</div><div class="data-meta">Índice Sharpe</div></div><strong class="info">${{s.metrics.sharpe_ratio.toFixed(2)}}</strong></div>`).join("");
  const equityChart=dashboardCharts.find(c=>c.group==="equity");
  mainChart=renderDatasetChart(document.getElementById("mainChart"),equityChart);
  const drawdownComparison=dashboardCharts.find(c=>c.title.includes("Queda Máxima"));
  riskChart=renderDatasetChart(document.getElementById("riskChart"),drawdownComparison);
  document.getElementById("chartGrid").innerHTML=dashboardCharts.map((chart,index)=>`<article class="mini-chart-card ${{index===0?"wide":""}}" data-chart-group="${{chart.group}}" data-searchable="${{chart.title}}"><div class="mini-chart-head"><div><div class="page-kicker">${{groupLabels[chart.group]||chart.group}}</div><h3>${{chart.title}}</h3></div><button class="mini-chart-link" onclick="openChartModal('${{chart.id}}')"><i data-lucide="maximize-2"></i></button></div><div class="mini-chart-wrap"><canvas id="${{chart.id}}"></canvas></div></article>`).join("");
  dashboardCharts.forEach(chart=>chartInstances.push(renderDatasetChart(document.getElementById(chart.id),chart,true)));
  if(window.lucide)lucide.createIcons();
}}
const plotlyCharts=dashboardData.plotly_charts||[];
function renderPlotlyCharts(){{
  if(!plotlyCharts.length||!window.Plotly)return;
  document.getElementById("plotlyGrid").innerHTML=plotlyCharts.map(chart=>`<div class="plotly-card" data-searchable="${{chart.title}}"><div class="plotly-card-title">${{chart.title}}</div><div id="${{chart.id}}" class="plotly-wrap"></div></div>`).join("");
  const cfg={{responsive:true,displayModeBar:false,displaylogo:false}};
  const _abbrev={{'RSI Strategy (oversold=30, overbought=70)':'RSI (30/70)'}};
  plotlyCharts.forEach(chart=>{{
    const name=_abbrev[chart.title]||chart.title;
    const isMobile=window.innerWidth<=640;
    const _layout=Object.assign({{}},chart.figure.layout,{{
      title:'',
      legend:{{orientation:'h',x:0,y:-0.25,xanchor:'left',font:{{size:isMobile?10:11}},bgcolor:'rgba(0,0,0,0)'}},
      margin:{{t:8,b:isMobile?110:90,l:44,r:10}},
      autosize:true
    }});
    const el=document.getElementById(chart.id);
    if(el) Plotly.react(el,chart.figure.data,_layout,cfg);
  }});
  setTimeout(()=>plotlyCharts.forEach(c=>{{const el=document.getElementById(c.id);if(el)Plotly.Plots.resize(el);}}),150);
  window.addEventListener("resize",()=>plotlyCharts.forEach(c=>{{const el=document.getElementById(c.id);if(el)Plotly.Plots.resize(el);}}));
}}
function toggleMobileMenu(){{const d=document.getElementById("mobDrawer");d.classList.toggle("open");}}
document.addEventListener("DOMContentLoaded",()=>{{
  Chart.defaults.color="#94a3b8";Chart.defaults.borderColor="rgba(55,65,81,.36)";
  renderAssetBanner();
  renderDashboard();
  renderPlotlyCharts();
  document.getElementById("globalSearch").addEventListener("input",applySearch);
  document.addEventListener("keydown",(e)=>{{if(e.key==="Escape"){{closeChartModal();closeSidebar();}}}});
  document.addEventListener("click",(e)=>{{if(!e.target.closest("#mobDrawer")&&!e.target.closest(".mob-btn"))document.getElementById("mobDrawer").classList.remove("open");}});
}});
</script>
</body>
</html>"""
