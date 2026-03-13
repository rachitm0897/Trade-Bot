class TradingBotError(Exception):
    """Base exception for the trading bot."""


class ValidationError(TradingBotError):
    """Raised when CLI or business input validation fails."""


class BinanceClientError(TradingBotError):
    """Raised when Binance API interaction fails."""


class ConfigurationError(TradingBotError):
    """Raised when required environment/configuration is missing."""