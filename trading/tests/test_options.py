import pytest

from trading.strategies.options import builders as ob


def test_bull_call_spread_is_defined_risk():
    strategy = ob.bull_call_spread(buy_strike=100, buy_premium=5, sell_strike=110, sell_premium=2, quantity=50)
    analysis = strategy.analyze()
    assert analysis.max_profit_unlimited is False
    assert analysis.max_loss_unlimited is False
    # max profit = (spread width - net debit) * qty = (10 - 3) * 50
    assert analysis.max_profit == pytest.approx(350)
    # max loss = net debit * qty = 3 * 50
    assert analysis.max_loss == pytest.approx(-150)


def test_long_straddle_has_unlimited_upside_and_capped_downside():
    strategy = ob.long_straddle(strike=100, call_premium=4, put_premium=4, quantity=50)
    analysis = strategy.analyze()
    assert analysis.max_profit_unlimited is True
    assert analysis.max_loss_unlimited is False
    assert analysis.max_loss == pytest.approx(-400)  # (call premium + put premium) * qty


def test_short_straddle_has_unlimited_loss():
    strategy = ob.short_straddle(strike=100, call_premium=4, put_premium=4, quantity=50)
    analysis = strategy.analyze()
    assert analysis.max_loss_unlimited is True
    assert analysis.max_profit_unlimited is False
    assert analysis.max_profit == pytest.approx(400)  # net premium collected


def test_iron_condor_is_defined_risk_both_sides():
    strategy = ob.iron_condor(
        put_buy_strike=90, put_buy_premium=1,
        put_sell_strike=95, put_sell_premium=2,
        call_sell_strike=105, call_sell_premium=2,
        call_buy_strike=110, call_buy_premium=1,
        quantity=50,
    )
    analysis = strategy.analyze()
    assert analysis.max_profit_unlimited is False
    assert analysis.max_loss_unlimited is False
    assert len(analysis.breakeven_points) == 2


def test_covered_call_caps_upside_but_not_downside_to_zero():
    strategy = ob.covered_call(stock_entry_price=100, call_strike=110, call_premium=3, quantity=50)
    analysis = strategy.analyze(spot_range=(0, 200))
    assert analysis.max_profit_unlimited is False
    # max profit = (strike - entry + premium) * qty = (110-100+3)*50
    assert analysis.max_profit == pytest.approx(650)
