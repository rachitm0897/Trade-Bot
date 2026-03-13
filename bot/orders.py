from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient
from bot.validators import (
    quantize_price,
    quantize_quantity,
    to_api_decimal,
    validate_min_notional,
    validate_stop_limit_logic,
)


class OrderService:
    """
    Order business logic.
    Supports:
      - MARKET
      - LIMIT
      - STOP_LIMIT
    """

    def __init__(self, client: BinanceFuturesClient, logger) -> None:
        self.client = client
        self.logger = logger

    def _reference_price(self, symbol: str) -> Decimal:
        return self.client.decimal_from_mark_price(self.client.get_mark_price(symbol))

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        working_type: str = "CONTRACT_PRICE",
    ) -> Dict[str, Any]:
        symbol_info = self.client.get_symbol_info(symbol)
        adjusted_qty = quantize_quantity(quantity, symbol_info, order_type)

        if order_type == "MARKET":
            mark_price = self._reference_price(symbol)
            estimated_notional = validate_min_notional(
                quantity=adjusted_qty,
                symbol_info=symbol_info,
                order_type="MARKET",
                mark_price=mark_price,
            )

            payload = {
                "symbol": symbol,
                "side": side,
                "type": "MARKET",
                "quantity": to_api_decimal(adjusted_qty),
                "newOrderRespType": "RESULT",
            }

            self.logger.info(
                "Validated MARKET order | symbol=%s side=%s quantity=%s mark_price=%s estimated_notional=%s",
                symbol,
                side,
                adjusted_qty,
                mark_price,
                estimated_notional,
            )
            self.logger.info("Placing MARKET order | payload=%s", payload)

            response = self.client.create_standard_order(payload)
            self.logger.info("MARKET order placement response | response=%s", response)

            order_id = response.get("orderId")
            if order_id is not None:
                try:
                    final_state = self.client.query_standard_order(symbol, int(order_id))
                    self.logger.info("MARKET order final state | response=%s", final_state)
                    return final_state
                except Exception as exc:
                    self.logger.warning("Could not query MARKET order after placement | error=%s", exc)

            return response

        if order_type == "LIMIT":
            adjusted_price = quantize_price(price, symbol_info, "price")
            estimated_notional = validate_min_notional(
                quantity=adjusted_qty,
                symbol_info=symbol_info,
                order_type="LIMIT",
                price=adjusted_price,
            )

            payload = {
                "symbol": symbol,
                "side": side,
                "type": "LIMIT",
                "quantity": to_api_decimal(adjusted_qty),
                "price": to_api_decimal(adjusted_price),
                "timeInForce": "GTC",
                "newOrderRespType": "RESULT",
            }

            self.logger.info(
                "Validated LIMIT order | symbol=%s side=%s quantity=%s price=%s estimated_notional=%s",
                symbol,
                side,
                adjusted_qty,
                adjusted_price,
                estimated_notional,
            )
            self.logger.info("Placing LIMIT order | payload=%s", payload)

            response = self.client.create_standard_order(payload)
            self.logger.info("LIMIT order placement response | response=%s", response)

            order_id = response.get("orderId")
            if order_id is not None:
                try:
                    final_state = self.client.query_standard_order(symbol, int(order_id))
                    self.logger.info("LIMIT order final state | response=%s", final_state)
                    return final_state
                except Exception as exc:
                    self.logger.warning("Could not query LIMIT order after placement | error=%s", exc)

            return response

        if order_type == "STOP_LIMIT":
            adjusted_price = quantize_price(price, symbol_info, "price")
            adjusted_stop_price = quantize_price(stop_price, symbol_info, "stop_price")
            reference_price = self._reference_price(symbol)

            validate_stop_limit_logic(
                side=side,
                price=adjusted_price,
                stop_price=adjusted_stop_price,
                current_reference_price=reference_price,
            )

            estimated_notional = validate_min_notional(
                quantity=adjusted_qty,
                symbol_info=symbol_info,
                order_type="STOP_LIMIT",
                price=adjusted_price,
            )

            payload = {
                "algoType": "CONDITIONAL",
                "symbol": symbol,
                "side": side,
                "type": "STOP",
                "quantity": to_api_decimal(adjusted_qty),
                "price": to_api_decimal(adjusted_price),
                "triggerPrice": to_api_decimal(adjusted_stop_price),
                "timeInForce": "GTC",
                "workingType": working_type,
                "newOrderRespType": "ACK",
            }

            self.logger.info(
                "Validated STOP_LIMIT order | symbol=%s side=%s quantity=%s price=%s stop_price=%s ref_price=%s estimated_notional=%s working_type=%s",
                symbol,
                side,
                adjusted_qty,
                adjusted_price,
                adjusted_stop_price,
                reference_price,
                estimated_notional,
                working_type,
            )
            self.logger.info("Placing STOP_LIMIT algo order | payload=%s", payload)

            response = self.client.create_algo_order(payload)
            self.logger.info("STOP_LIMIT algo order placement response | response=%s", response)

            algo_id = response.get("algoId")
            if algo_id is not None:
                try:
                    final_state = self.client.query_algo_order(int(algo_id))
                    self.logger.info("STOP_LIMIT algo order state | response=%s", final_state)
                    return final_state
                except Exception as exc:
                    self.logger.warning("Could not query STOP_LIMIT algo order after placement | error=%s", exc)

            return response

        raise ValueError(f"Unsupported order type: {order_type}")

    def summarize_order(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Produce a common summary shape for CLI printing.

        Standard orders usually have:
            orderId, status, executedQty, avgPrice

        Algo/stop-limit orders usually have:
            algoId, algoStatus, triggerPrice, price, quantity
        """
        if "algoId" in response:
            return {
                "kind": "ALGO",
                "symbol": response.get("symbol"),
                "id": response.get("algoId"),
                "status": response.get("algoStatus"),
                "side": response.get("side"),
                "type": response.get("orderType") or response.get("type"),
                "origQty": response.get("quantity"),
                "executedQty": response.get("executedQty"),
                "price": response.get("price"),
                "stopPrice": response.get("triggerPrice"),
                "avgPrice": response.get("avgPrice"),
                "timeInForce": response.get("timeInForce"),
                "updateTime": response.get("updateTime"),
            }

        return {
            "kind": "STANDARD",
            "symbol": response.get("symbol"),
            "id": response.get("orderId"),
            "status": response.get("status"),
            "side": response.get("side"),
            "type": response.get("type"),
            "origQty": response.get("origQty"),
            "executedQty": response.get("executedQty"),
            "price": response.get("price"),
            "stopPrice": response.get("stopPrice"),
            "avgPrice": response.get("avgPrice"),
            "timeInForce": response.get("timeInForce"),
            "updateTime": response.get("updateTime"),
        }