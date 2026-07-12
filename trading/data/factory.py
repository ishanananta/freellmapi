from trading.config import Settings
from trading.data.providers.base import DataProvider


def get_data_provider(settings: Settings) -> DataProvider:
    if settings.data_provider == "yfinance":
        from trading.data.providers.yfinance_provider import YFinanceProvider

        return YFinanceProvider()

    if settings.data_provider == "kite":
        from trading.data.providers.kite_provider import KiteDataProvider

        return KiteDataProvider(
            api_key=settings.kite_api_key, access_token=settings.kite_access_token
        )

    if settings.data_provider == "upstox":
        from trading.data.providers.upstox_provider import UpstoxDataProvider

        return UpstoxDataProvider(access_token=settings.upstox_access_token)

    raise ValueError(
        f"Unknown DATA_PROVIDER '{settings.data_provider}'. Expected yfinance, kite, or upstox."
    )
