from trading.config import Settings
from trading.data.providers.base import DataProvider
from trading.execution.broker import Broker


def get_broker(settings: Settings, data_provider: DataProvider) -> Broker:
    if settings.broker == "paper":
        from trading.execution.paper_broker import PaperBroker

        return PaperBroker(data_provider=data_provider, starting_cash=settings.total_capital)

    if settings.broker in ("kite", "upstox") and not settings.live_trading_enabled:
        raise ValueError(
            f"BROKER='{settings.broker}' requires LIVE_TRADING_ENABLED=true — "
            "set it explicitly once you intend to place real orders."
        )

    if settings.broker == "kite":
        from trading.execution.kite_broker import KiteBroker

        return KiteBroker(
            api_key=settings.kite_api_key,
            access_token=settings.kite_access_token,
            confirm_live=True,
        )

    if settings.broker == "upstox":
        from trading.execution.upstox_broker import UpstoxBroker

        return UpstoxBroker(access_token=settings.upstox_access_token, confirm_live=True)

    raise ValueError(f"Unknown BROKER '{settings.broker}'. Expected paper, kite, or upstox.")
