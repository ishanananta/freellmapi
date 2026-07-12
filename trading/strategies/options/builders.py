from trading.strategies.options.base import OptionLeg, OptionStrategy


def bull_call_spread(buy_strike: float, buy_premium: float, sell_strike: float, sell_premium: float, quantity: int) -> OptionStrategy:
    """Moderately bullish, defined-risk: buy a lower-strike call, sell a higher-strike call."""
    return OptionStrategy(
        name="Bull Call Spread",
        legs=[
            OptionLeg("CALL", "LONG", buy_strike, buy_premium, quantity),
            OptionLeg("CALL", "SHORT", sell_strike, sell_premium, quantity),
        ],
    )


def bear_put_spread(buy_strike: float, buy_premium: float, sell_strike: float, sell_premium: float, quantity: int) -> OptionStrategy:
    """Moderately bearish, defined-risk: buy a higher-strike put, sell a lower-strike put."""
    return OptionStrategy(
        name="Bear Put Spread",
        legs=[
            OptionLeg("PUT", "LONG", buy_strike, buy_premium, quantity),
            OptionLeg("PUT", "SHORT", sell_strike, sell_premium, quantity),
        ],
    )


def bull_put_spread(sell_strike: float, sell_premium: float, buy_strike: float, buy_premium: float, quantity: int) -> OptionStrategy:
    """Bullish income strategy: sell a higher-strike put, buy a lower-strike put for protection."""
    return OptionStrategy(
        name="Bull Put Spread",
        legs=[
            OptionLeg("PUT", "SHORT", sell_strike, sell_premium, quantity),
            OptionLeg("PUT", "LONG", buy_strike, buy_premium, quantity),
        ],
    )


def bear_call_spread(sell_strike: float, sell_premium: float, buy_strike: float, buy_premium: float, quantity: int) -> OptionStrategy:
    """Bearish income strategy: sell a lower-strike call, buy a higher-strike call for protection."""
    return OptionStrategy(
        name="Bear Call Spread",
        legs=[
            OptionLeg("CALL", "SHORT", sell_strike, sell_premium, quantity),
            OptionLeg("CALL", "LONG", buy_strike, buy_premium, quantity),
        ],
    )


def long_straddle(strike: float, call_premium: float, put_premium: float, quantity: int) -> OptionStrategy:
    """Bet on a big move either direction: buy a call and a put at the same strike."""
    return OptionStrategy(
        name="Long Straddle",
        legs=[
            OptionLeg("CALL", "LONG", strike, call_premium, quantity),
            OptionLeg("PUT", "LONG", strike, put_premium, quantity),
        ],
    )


def short_straddle(strike: float, call_premium: float, put_premium: float, quantity: int) -> OptionStrategy:
    """Bet on low realized volatility: sell a call and a put at the same strike.
    Unlimited loss potential — position sizing / stop rules matter here more than most."""
    return OptionStrategy(
        name="Short Straddle",
        legs=[
            OptionLeg("CALL", "SHORT", strike, call_premium, quantity),
            OptionLeg("PUT", "SHORT", strike, put_premium, quantity),
        ],
    )


def long_strangle(call_strike: float, call_premium: float, put_strike: float, put_premium: float, quantity: int) -> OptionStrategy:
    """Cheaper, wider version of a long straddle: buy an OTM call and an OTM put."""
    return OptionStrategy(
        name="Long Strangle",
        legs=[
            OptionLeg("CALL", "LONG", call_strike, call_premium, quantity),
            OptionLeg("PUT", "LONG", put_strike, put_premium, quantity),
        ],
    )


def short_strangle(call_strike: float, call_premium: float, put_strike: float, put_premium: float, quantity: int) -> OptionStrategy:
    """Income from range-bound movement: sell an OTM call and an OTM put. Unlimited loss potential."""
    return OptionStrategy(
        name="Short Strangle",
        legs=[
            OptionLeg("CALL", "SHORT", call_strike, call_premium, quantity),
            OptionLeg("PUT", "SHORT", put_strike, put_premium, quantity),
        ],
    )


def iron_condor(
    put_buy_strike: float,
    put_buy_premium: float,
    put_sell_strike: float,
    put_sell_premium: float,
    call_sell_strike: float,
    call_sell_premium: float,
    call_buy_strike: float,
    call_buy_premium: float,
    quantity: int,
) -> OptionStrategy:
    """Defined-risk income strategy for a range-bound market: a bull put spread
    combined with a bear call spread. Strikes ordered put_buy < put_sell <
    call_sell < call_buy."""
    return OptionStrategy(
        name="Iron Condor",
        legs=[
            OptionLeg("PUT", "LONG", put_buy_strike, put_buy_premium, quantity),
            OptionLeg("PUT", "SHORT", put_sell_strike, put_sell_premium, quantity),
            OptionLeg("CALL", "SHORT", call_sell_strike, call_sell_premium, quantity),
            OptionLeg("CALL", "LONG", call_buy_strike, call_buy_premium, quantity),
        ],
    )


def covered_call(stock_entry_price: float, call_strike: float, call_premium: float, quantity: int) -> OptionStrategy:
    """Own the stock/futures, sell an OTM call against it to collect premium
    and cap upside — a common way to generate yield on an existing holding."""
    return OptionStrategy(
        name="Covered Call",
        legs=[
            OptionLeg("UNDERLYING", "LONG", None, stock_entry_price, quantity),
            OptionLeg("CALL", "SHORT", call_strike, call_premium, quantity),
        ],
    )


def protective_put(stock_entry_price: float, put_strike: float, put_premium: float, quantity: int) -> OptionStrategy:
    """Own the stock/futures, buy an OTM put as insurance against a crash —
    caps downside for the cost of the put premium."""
    return OptionStrategy(
        name="Protective Put",
        legs=[
            OptionLeg("UNDERLYING", "LONG", None, stock_entry_price, quantity),
            OptionLeg("PUT", "LONG", put_strike, put_premium, quantity),
        ],
    )


BUILDERS = {
    "bull_call_spread": bull_call_spread,
    "bear_put_spread": bear_put_spread,
    "bull_put_spread": bull_put_spread,
    "bear_call_spread": bear_call_spread,
    "long_straddle": long_straddle,
    "short_straddle": short_straddle,
    "long_strangle": long_strangle,
    "short_strangle": short_strangle,
    "iron_condor": iron_condor,
    "covered_call": covered_call,
    "protective_put": protective_put,
}
