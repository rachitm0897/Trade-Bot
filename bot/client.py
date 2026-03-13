import hashlib
import hmac
import os
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.exceptions import BinanceClientError, ConfigurationError


class BinanceFuturesClient:
    """
    Lightweight Binance USDⓈ-M Futures Testnet REST client.

    Normal orders:
        POST /fapi/v1/order

    Conditional/algo orders (used for STOP-LIMIT):
        POST /fapi/v1/algoOrder
    """

    BASE_URL = "https://testnet.binancefuture.com"

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        timeout: int = 15,
    ) -> None:
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")
        self.timeout = timeout

        if not self.api_key or not self.api_secret:
            raise ConfigurationError(
                "Missing BINANCE_API_KEY or BINANCE_API_SECRET in environment."
            )

        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query_string = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        signed = dict(params)
        signed["signature"] = signature
        return signed

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        url = f"{self.BASE_URL}{path}"
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params.setdefault("recvWindow", 5000)
            params = self._sign_params(params)

        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=self.timeout)
            elif method.upper() == "POST":
                response = self.session.post(url, params=params, timeout=self.timeout)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=params, timeout=self.timeout)
            else:
                raise BinanceClientError(f"Unsupported HTTP method: {method}")

        except requests.RequestException as exc:
            raise BinanceClientError(f"Network/API request failed: {exc}") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise BinanceClientError(
                f"Non-JSON response from Binance (status={response.status_code})"
            ) from exc

        if response.status_code >= 400 or "code" in data and data.get("code") not in (0, None):
            code = data.get("code", response.status_code)
            msg = data.get("msg", "Unknown Binance API error")
            raise BinanceClientError(f"APIError(code={code}): {msg}")

        return data

    # ---------- public endpoints ----------

    def ping(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/ping")

    def get_exchange_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        exchange_info = self.get_exchange_info()
        wanted = symbol.upper()

        for item in exchange_info.get("symbols", []):
            if item.get("symbol") == wanted:
                return item

        raise BinanceClientError(f"Symbol '{wanted}' not found on Binance Futures Testnet.")

    def get_mark_price(self, symbol: str) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/premiumIndex", {"symbol": symbol.upper()})

    # ---------- private endpoints ----------

    def get_account_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def create_standard_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/fapi/v1/order", params=payload, signed=True)

    def query_standard_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol.upper(), "orderId": order_id},
            signed=True,
        )

    def create_algo_order(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/fapi/v1/algoOrder", params=payload, signed=True)

    def query_algo_order(self, algo_id: int) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/fapi/v1/algoOrder",
            params={"algoId": algo_id},
            signed=True,
        )

    @staticmethod
    def decimal_from_mark_price(data: Dict[str, Any]) -> Decimal:
        return Decimal(str(data["markPrice"]))