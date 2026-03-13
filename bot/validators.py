from decimal import Decimal, InvalidOperation, ROUND_DOWN
from typing import Any, Dict, Optional, Tuple

from bot.exceptions import ValidationError


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
VALID_WORKING_TYPES = {"MARK_PRICE", "CONTRACT_PRICE"}


def normalize_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("symbol cannot be empty.")
    return symbol.strip().upper()


def validate_side(side: str) -> str:
    value = side.strip().upper()
    if value not in VALID_SIDES:
        raise ValidationError("side must be BUY or SELL.")
    return value


def validate_order_type(order_type: str) -> str:
    value = order_type.strip().upper()
    if value not in VALID_ORDER_TYPES:
        raise ValidationError("order_type must be MARKET, LIMIT, or STOP_LIMIT.")
    return value


def validate_working_type(working_type: str) -> str:
    value = working_type.strip().upper()
    if value not in VALID_WORKING_TYPES:
        raise ValidationError("working_type must be MARK_PRICE or CONTRACT_PRICE.")
    return value


def parse_decimal(value: Optional[str], field_name: str) -> Optional[Decimal]:
    if value is None:
        return None
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a valid number.")

    if parsed <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return parsed


def validate_cli_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str],
    stop_price: Optional[str],
    working_type: str,
) -> Tuple[str, str, str, Decimal, Optional[Decimal], Optional[Decimal], str]:
    symbol_v = normalize_symbol(symbol)
    side_v = validate_side(side)
    order_type_v = validate_order_type(order_type)
    quantity_v = parse_decimal(quantity, "quantity")
    price_v = parse_decimal(price, "price")
    stop_price_v = parse_decimal(stop_price, "stop_price")
    working_type_v = validate_working_type(working_type)

    if order_type_v == "MARKET":
        if price_v is not None:
            raise ValidationError("price is not allowed for MARKET orders.")
        if stop_price_v is not None:
            raise ValidationError("stop_price is not allowed for MARKET orders.")

    elif order_type_v == "LIMIT":
        if price_v is None:
            raise ValidationError("price is required for LIMIT orders.")
        if stop_price_v is not None:
            raise ValidationError("stop_price is not allowed for LIMIT orders.")

    elif order_type_v == "STOP_LIMIT":
        if price_v is None:
            raise ValidationError("price is required for STOP_LIMIT orders.")
        if stop_price_v is None:
            raise ValidationError("stop_price is required for STOP_LIMIT orders.")

    return (
        symbol_v,
        side_v,
        order_type_v,
        quantity_v,
        price_v,
        stop_price_v,
        working_type_v,
    )


def get_filter(symbol_info: Dict[str, Any], filter_type: str) -> Dict[str, Any]:
    for item in symbol_info.get("filters", []):
        if item.get("filterType") == filter_type:
            return item
    raise ValidationError(f"Missing required symbol filter: {filter_type}")


def floor_to_step(value: Decimal, step: Decimal) -> Decimal:
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


def quantize_quantity(quantity: Decimal, symbol_info: Dict[str, Any], order_type: str) -> Decimal:
    filter_name = "MARKET_LOT_SIZE" if order_type == "MARKET" else "LOT_SIZE"

    try:
        lot_filter = get_filter(symbol_info, filter_name)
    except ValidationError:
        lot_filter = get_filter(symbol_info, "LOT_SIZE")

    min_qty = Decimal(lot_filter["minQty"])
    max_qty = Decimal(lot_filter["maxQty"])
    step_size = Decimal(lot_filter["stepSize"])

    adjusted = floor_to_step(quantity, step_size)

    if adjusted < min_qty:
        raise ValidationError(
            f"quantity too small after exchange step adjustment. Minimum allowed: {min_qty}"
        )
    if adjusted > max_qty:
        raise ValidationError(
            f"quantity too large. Maximum allowed: {max_qty}"
        )
    return adjusted


def quantize_price(price: Decimal, symbol_info: Dict[str, Any], field_name: str) -> Decimal:
    price_filter = get_filter(symbol_info, "PRICE_FILTER")

    min_price = Decimal(price_filter["minPrice"])
    max_price = Decimal(price_filter["maxPrice"])
    tick_size = Decimal(price_filter["tickSize"])

    adjusted = floor_to_step(price, tick_size)

    if adjusted < min_price:
        raise ValidationError(
            f"{field_name} too small after tick adjustment. Minimum allowed: {min_price}"
        )
    if adjusted > max_price:
        raise ValidationError(
            f"{field_name} too large. Maximum allowed: {max_price}"
        )
    return adjusted


def get_min_notional(symbol_info: Dict[str, Any]) -> Decimal:
    for item in symbol_info.get("filters", []):
        if item.get("filterType") in {"MIN_NOTIONAL", "NOTIONAL"}:
            raw = item.get("notional") or item.get("minNotional")
            if raw is not None:
                return Decimal(str(raw))

    # Futures testnet commonly enforces ~100 USDT minimum notional for BTCUSDT.
    return Decimal("100")


def validate_min_notional(
    quantity: Decimal,
    symbol_info: Dict[str, Any],
    order_type: str,
    price: Optional[Decimal] = None,
    mark_price: Optional[Decimal] = None,
) -> Decimal:
    min_notional = get_min_notional(symbol_info)

    if order_type in {"LIMIT", "STOP_LIMIT"}:
        if price is None:
            raise ValidationError("price is required to validate notional.")
        notional = quantity * price
    elif order_type == "MARKET":
        if mark_price is None:
            raise ValidationError("mark price is required to validate market notional.")
        notional = quantity * mark_price
    else:
        raise ValidationError(f"Unsupported order type for notional validation: {order_type}")

    if notional < min_notional:
        raise ValidationError(
            f"order notional too small: estimated {notional:.8f} USDT, "
            f"minimum required is {min_notional} USDT. Increase quantity or price."
        )

    return notional


def validate_stop_limit_logic(
    side: str,
    price: Decimal,
    stop_price: Decimal,
    current_reference_price: Decimal,
) -> None:
    """
    Basic sanity checks to catch obvious bad stop-limit instructions.

    BUY stop-limit is usually used above current price.
    SELL stop-limit is usually used below current price.
    We keep the checks practical, not dogmatic.
    """
    if side == "BUY":
        if stop_price < current_reference_price:
            raise ValidationError(
                "For a BUY STOP_LIMIT order, stop_price should usually be at or above the current reference price."
            )
        if price < stop_price:
            raise ValidationError(
                "For a BUY STOP_LIMIT order, limit price should usually be >= stop_price."
            )

    elif side == "SELL":
        if stop_price > current_reference_price:
            raise ValidationError(
                "For a SELL STOP_LIMIT order, stop_price should usually be at or below the current reference price."
            )
        if price > stop_price:
            raise ValidationError(
                "For a SELL STOP_LIMIT order, limit price should usually be <= stop_price."
            )


def to_api_decimal(value: Decimal) -> str:
    return format(value.normalize(), "f")