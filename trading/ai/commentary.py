from openai import OpenAI

from trading.backtest.runner import BacktestResult
from trading.config import Settings
from trading.strategies.options.base import OptionStrategy, PayoffAnalysis

_SYSTEM_PROMPT = (
    "You are an expert quantitative developer and full-stack engineer with deep "
    "expertise in algorithmic trading, Python, and the Indian financial markets "
    "(NSE/BSE). Be concise, concrete, and specific to the numbers given. Never "
    "give investment advice framed as a recommendation to trade — describe what "
    "the data shows and the risks involved."
)


class AICommentary:
    """Thin wrapper around FreeLLMAPI's OpenAI-compatible endpoint
    (this repo's own server) used to turn strategy/backtest/options output
    into plain-English explanations for the Streamlit dashboard."""

    def __init__(self, settings: Settings):
        self.client = OpenAI(
            base_url=settings.freellmapi_base_url,
            api_key=settings.freellmapi_api_key or "not-required-for-localhost",
        )
        self.model = settings.freellmapi_model

    def _complete(self, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.4,
        )
        return response.choices[0].message.content or ""

    def explain_strategy(self, label: str, description: str, params: dict) -> str:
        prompt = (
            f"Explain the '{label}' trading strategy in 3-4 sentences for a retail "
            f"trader. Strategy summary: {description}\n"
            f"Configured parameters: {params}\n"
            "Cover: what triggers entry, how the stop-loss/target work, and what "
            "market condition this strategy is best suited for."
        )
        return self._complete(prompt)

    def explain_backtest(self, label: str, result: BacktestResult) -> str:
        prompt = (
            f"Analyze this backtest of the '{label}' strategy:\n"
            f"- Total return: {result.total_return_pct:.2f}%\n"
            f"- CAGR: {result.cagr_pct:.2f}%\n"
            f"- Sharpe ratio: {result.sharpe_ratio}\n"
            f"- Max drawdown: {result.max_drawdown_pct:.2f}%\n"
            f"- Win rate: {result.win_rate_pct:.2f}% ({result.won_trades}/{result.total_trades} trades)\n"
            "In 4-5 sentences: assess whether these numbers suggest a robust edge "
            "or noise, flag the biggest risk (e.g. drawdown vs win rate vs sample "
            "size), and suggest one concrete way to validate further."
        )
        return self._complete(prompt)

    def explain_options_strategy(self, strategy: OptionStrategy, analysis: PayoffAnalysis) -> str:
        max_profit = "Unlimited" if analysis.max_profit_unlimited else f"{analysis.max_profit:.2f}"
        max_loss = "Unlimited" if analysis.max_loss_unlimited else f"{analysis.max_loss:.2f}"
        legs_desc = "; ".join(
            f"{leg.position} {leg.instrument}"
            + (f" @ strike {leg.strike}" if leg.strike else f" @ {leg.premium}")
            + f" x{leg.quantity}"
            for leg in strategy.legs
        )
        prompt = (
            f"Explain the F&O strategy '{strategy.name}' for a retail trader:\n"
            f"Legs: {legs_desc}\n"
            f"Net premium (received if positive, paid if negative): {analysis.net_premium:.2f}\n"
            f"Max profit: {max_profit}\n"
            f"Max loss: {max_loss}\n"
            f"Breakeven point(s): {[round(b, 2) for b in analysis.breakeven_points]}\n"
            "In 4-5 sentences: explain the market view this strategy expresses, "
            "when it makes/loses money, and the key risk to manage (assignment, "
            "unlimited loss side, or margin)."
        )
        return self._complete(prompt)

    def market_regime_commentary(self, symbol: str, trend: str, volatility: str, volume_note: str) -> str:
        prompt = (
            f"Given current conditions for {symbol} — trend: {trend}, volatility: "
            f"{volatility}, volume: {volume_note} — recommend the strategy *type* "
            "(trend-following, mean-reversion, breakout, or options income/hedge) "
            "best suited to this regime, and name one thing to avoid right now. "
            "3-4 sentences."
        )
        return self._complete(prompt)
