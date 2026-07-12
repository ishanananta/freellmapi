import sys
import threading
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

# Streamlit puts this script's own directory on sys.path, not the repo root,
# so the `trading.*` absolute imports below need the parent dir added
# explicitly — otherwise `streamlit run app.py` fails with ModuleNotFoundError
# regardless of the caller's cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from trading.ai.commentary import AICommentary
from trading.backtest.runner import run_backtest
from trading.config import load_settings
from trading.data.factory import get_data_provider
from trading.execution.factory import get_broker
from trading.execution.live_trader import LiveTrader
from trading.risk.manager import RiskManager
from trading.strategies.options import builders as ob
from trading.strategies.options.base import PayoffAnalysis
from trading.strategies.registry import STRATEGIES, get_strategy

st.set_page_config(page_title="Algo Trading Dashboard", layout="wide")

settings = load_settings()

if "risk_manager" not in st.session_state:
    st.session_state.risk_manager = RiskManager(
        total_capital=settings.total_capital,
        max_daily_loss_pct=settings.max_daily_loss_pct,
        risk_per_trade_pct=settings.risk_per_trade_pct,
    )
if "data_provider" not in st.session_state:
    st.session_state.data_provider = get_data_provider(settings)
if "broker" not in st.session_state:
    st.session_state.broker = get_broker(settings, st.session_state.data_provider)
if "live_trader" not in st.session_state:
    st.session_state.live_trader = None
if "trader_thread" not in st.session_state:
    st.session_state.trader_thread = None

st.title("Algorithmic Trading Dashboard")
st.caption(
    f"Data: **{settings.data_provider}** · Broker: **{settings.broker}** "
    + ("(paper — no real orders)" if settings.broker == "paper" else "(⚠️ real orders)")
)

tab_backtest, tab_live, tab_options, tab_settings = st.tabs(
    ["Backtest", "Live / Paper Trading", "F&O Strategy Builder", "Settings"]
)

# --------------------------------------------------------------------------
# Backtest tab
# --------------------------------------------------------------------------
with tab_backtest:
    st.subheader("Strategy backtest")
    col1, col2, col3 = st.columns(3)
    with col1:
        strategy_key = st.selectbox(
            "Strategy",
            options=list(STRATEGIES.keys()),
            format_func=lambda k: STRATEGIES[k].label,
        )
    with col2:
        symbol = st.text_input("Symbol", value="RELIANCE")
    with col3:
        interval = st.selectbox("Interval", options=["1d", "1h", "15m", "5m"], index=0)

    col4, col5 = st.columns(2)
    with col4:
        start_date = st.date_input("Start date", value=date.today() - timedelta(days=365 * 2))
    with col5:
        end_date = st.date_input("End date", value=date.today())

    strategy_def = get_strategy(strategy_key)
    st.caption(strategy_def.description)

    if st.button("Run backtest", type="primary"):
        with st.spinner("Running backtest..."):
            try:
                result = run_backtest(
                    provider=st.session_state.data_provider,
                    symbol=symbol,
                    strategy_cls=strategy_def.strategy_cls,
                    start=start_date.strftime("%Y-%m-%d"),
                    end=end_date.strftime("%Y-%m-%d"),
                    total_capital=settings.total_capital,
                    max_daily_loss_pct=settings.max_daily_loss_pct,
                    risk_per_trade_pct=settings.risk_per_trade_pct,
                    interval=interval,
                    strategy_params=strategy_def.default_params,
                )
            except Exception as exc:
                st.error(f"Backtest failed: {exc}")
                result = None

        if result:
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Total return", f"{result.total_return_pct:.2f}%")
            m2.metric("CAGR", f"{result.cagr_pct:.2f}%")
            m3.metric("Sharpe", f"{result.sharpe_ratio:.2f}" if result.sharpe_ratio else "N/A")
            m4.metric("Max drawdown", f"{result.max_drawdown_pct:.2f}%")
            m5.metric("Win rate", f"{result.win_rate_pct:.1f}% ({result.won_trades}/{result.total_trades})")

            with st.spinner("Generating AI commentary..."):
                try:
                    commentary = AICommentary(settings).explain_backtest(strategy_def.label, result)
                    st.info(commentary)
                except Exception as exc:
                    st.warning(f"AI commentary unavailable (is FreeLLMAPI server running?): {exc}")

# --------------------------------------------------------------------------
# Live / paper trading tab
# --------------------------------------------------------------------------
with tab_live:
    st.subheader("Live / paper trading")

    if settings.broker != "paper" and not settings.live_trading_enabled:
        st.error("BROKER is set to a real broker but LIVE_TRADING_ENABLED is not true. Fix your .env.")

    col1, col2 = st.columns(2)
    with col1:
        live_symbol = st.text_input("Symbol to trade", value="RELIANCE", key="live_symbol")
    with col2:
        live_strategy_key = st.selectbox(
            "Strategy",
            options=[k for k, v in STRATEGIES.items() if v.signal_fn is not None],
            format_func=lambda k: STRATEGIES[k].label,
            key="live_strategy",
        )
    poll_seconds = st.number_input("Poll interval (seconds)", min_value=10, value=60, step=10)

    is_running = st.session_state.live_trader is not None and st.session_state.live_trader.running

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Start bot", disabled=is_running, type="primary"):
            strategy_def = get_strategy(live_strategy_key)
            trader = LiveTrader(
                symbol=live_symbol,
                data_provider=st.session_state.data_provider,
                broker=st.session_state.broker,
                risk_manager=st.session_state.risk_manager,
                signal_fn=lambda df: strategy_def.signal_fn(df, **strategy_def.default_params),
            )
            st.session_state.live_trader = trader
            thread = threading.Thread(target=trader.run_forever, args=(poll_seconds,), daemon=True)
            st.session_state.trader_thread = thread
            thread.start()
            st.rerun()
    with c2:
        if st.button("Stop bot", disabled=not is_running):
            st.session_state.live_trader.stop()
            st.rerun()

    st.write("Status: " + ("🟢 Running" if is_running else "🔴 Stopped"))

    st.markdown("#### Positions")
    positions = st.session_state.broker.get_positions()
    if positions:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Symbol": p.symbol,
                        "Quantity": p.quantity,
                        "Avg price": p.average_price,
                        "Unrealized P&L": p.unrealized_pnl,
                    }
                    for p in positions
                ]
            ),
            use_container_width=True,
        )
    else:
        st.write("No open positions.")

    b1, b2 = st.columns(2)
    b1.metric("Balance", f"{st.session_state.broker.get_balance():,.2f}")
    b2.metric("Today's P&L", f"{st.session_state.risk_manager.daily_pnl:,.2f}")

    if st.button("Refresh"):
        st.rerun()

# --------------------------------------------------------------------------
# F&O strategy builder tab
# --------------------------------------------------------------------------
with tab_options:
    st.subheader("F&O strategy builder")
    st.caption(
        "Enter strikes/premiums from your broker's option chain to see the "
        "payoff diagram, max profit/loss, and breakeven points at expiry."
    )

    builder_key = st.selectbox("Strategy", options=list(ob.BUILDERS.keys()))
    quantity = st.number_input("Quantity (lots × lot size)", min_value=1, value=50, step=1)

    strategy = None
    if builder_key == "iron_condor":
        c1, c2, c3, c4 = st.columns(4)
        put_buy_strike = c1.number_input("Put buy strike", value=90.0)
        put_buy_premium = c1.number_input("Put buy premium", value=1.0)
        put_sell_strike = c2.number_input("Put sell strike", value=95.0)
        put_sell_premium = c2.number_input("Put sell premium", value=2.0)
        call_sell_strike = c3.number_input("Call sell strike", value=105.0)
        call_sell_premium = c3.number_input("Call sell premium", value=2.0)
        call_buy_strike = c4.number_input("Call buy strike", value=110.0)
        call_buy_premium = c4.number_input("Call buy premium", value=1.0)
        strategy = ob.iron_condor(
            put_buy_strike, put_buy_premium, put_sell_strike, put_sell_premium,
            call_sell_strike, call_sell_premium, call_buy_strike, call_buy_premium, quantity,
        )
    elif builder_key in ("bull_call_spread", "bear_put_spread", "bull_put_spread", "bear_call_spread"):
        c1, c2 = st.columns(2)
        strike_a = c1.number_input("First strike", value=100.0)
        premium_a = c1.number_input("First premium", value=3.0)
        strike_b = c2.number_input("Second strike", value=110.0)
        premium_b = c2.number_input("Second premium", value=1.5)
        strategy = ob.BUILDERS[builder_key](strike_a, premium_a, strike_b, premium_b, quantity)
    elif builder_key in ("long_straddle", "short_straddle"):
        c1, c2 = st.columns(2)
        strike = c1.number_input("Strike", value=100.0)
        call_premium = c1.number_input("Call premium", value=3.0)
        put_premium = c2.number_input("Put premium", value=3.0)
        strategy = ob.BUILDERS[builder_key](strike, call_premium, put_premium, quantity)
    elif builder_key in ("long_strangle", "short_strangle"):
        c1, c2 = st.columns(2)
        call_strike = c1.number_input("Call strike", value=110.0)
        call_premium = c1.number_input("Call premium", value=1.5)
        put_strike = c2.number_input("Put strike", value=90.0)
        put_premium = c2.number_input("Put premium", value=1.5)
        strategy = ob.BUILDERS[builder_key](call_strike, call_premium, put_strike, put_premium, quantity)
    elif builder_key in ("covered_call", "protective_put"):
        c1, c2 = st.columns(2)
        stock_entry = c1.number_input("Stock entry price", value=100.0)
        opt_strike = c2.number_input("Option strike", value=110.0 if builder_key == "covered_call" else 90.0)
        opt_premium = c2.number_input("Option premium", value=2.0)
        strategy = ob.BUILDERS[builder_key](stock_entry, opt_strike, opt_premium, quantity)

    if strategy is not None and st.button("Analyze", type="primary"):
        analysis: PayoffAnalysis = strategy.analyze()
        st.line_chart(pd.DataFrame({"spot": analysis.spots, "payoff": analysis.payoffs}).set_index("spot"))

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Max profit", "Unlimited" if analysis.max_profit_unlimited else f"{analysis.max_profit:,.2f}")
        m2.metric("Max loss", "Unlimited" if analysis.max_loss_unlimited else f"{analysis.max_loss:,.2f}")
        m3.metric("Net premium", f"{analysis.net_premium:,.2f}")
        m4.metric("Breakeven(s)", ", ".join(f"{b:.2f}" for b in analysis.breakeven_points) or "—")

        with st.spinner("Generating AI commentary..."):
            try:
                commentary = AICommentary(settings).explain_options_strategy(strategy, analysis)
                st.info(commentary)
            except Exception as exc:
                st.warning(f"AI commentary unavailable (is FreeLLMAPI server running?): {exc}")

# --------------------------------------------------------------------------
# Settings tab
# --------------------------------------------------------------------------
with tab_settings:
    st.subheader("Current configuration (from .env)")
    st.json(
        {
            "total_capital": settings.total_capital,
            "max_daily_loss_pct": settings.max_daily_loss_pct,
            "risk_per_trade_pct": settings.risk_per_trade_pct,
            "data_provider": settings.data_provider,
            "broker": settings.broker,
            "live_trading_enabled": settings.live_trading_enabled,
            "freellmapi_base_url": settings.freellmapi_base_url,
            "freellmapi_model": settings.freellmapi_model,
        }
    )
    st.caption("Edit trading/.env (copied from trading/.env.example) and restart the app to change these.")
