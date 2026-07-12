import pytest

from trading.risk.manager import DailyLossLimitBreached, RiskManager


def make_manager():
    return RiskManager(total_capital=100_000, max_daily_loss_pct=2.0, risk_per_trade_pct=1.0)


def test_position_size_risks_configured_pct_of_capital():
    rm = make_manager()
    # risk_per_trade_pct=1% of 100,000 = 1,000; stop distance = 10 -> 100 shares
    size = rm.position_size(entry_price=100, stop_loss_price=90)
    assert size == 100


def test_position_size_raises_on_equal_entry_and_stop():
    rm = make_manager()
    with pytest.raises(ValueError):
        rm.position_size(entry_price=100, stop_loss_price=100)


def test_daily_loss_halts_new_trades():
    rm = make_manager()
    rm.record_fill_pnl(-2_100)  # exceeds 2% of 100,000 = 2,000
    assert rm.is_trading_halted() is True
    with pytest.raises(DailyLossLimitBreached):
        rm.position_size(entry_price=100, stop_loss_price=90)


def test_daily_loss_not_halted_within_cap():
    rm = make_manager()
    rm.record_fill_pnl(-500)
    assert rm.is_trading_halted() is False
    assert rm.position_size(entry_price=100, stop_loss_price=90) == 100


def test_open_pnl_counts_toward_halt():
    rm = make_manager()
    rm.update_open_pnl(-2_500)
    assert rm.is_trading_halted() is True
