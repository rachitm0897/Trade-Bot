import argparse
import sys
from decimal import Decimal

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient
from bot.exceptions import (
    BinanceClientError,
    ConfigurationError,
    TradingBotError,
    ValidationError,
)
from bot.logging_config import setup_logger
from bot.orders import OrderService
from bot.validators import validate_cli_inputs


MENU_SIDES = {
    "1": "BUY",
    "2": "SELL",
}

MENU_ORDER_TYPES = {
    "1": "MARKET",
    "2": "LIMIT",
    "3": "STOP_LIMIT",
}

MENU_WORKING_TYPES = {
    "1": "CONTRACT_PRICE",
    "2": "MARK_PRICE",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet trading bot with standard CLI and interactive mode."
    )

    parser.add_argument("--symbol", help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", help="BUY or SELL")
    parser.add_argument("--order_type", help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", help="Order quantity")
    parser.add_argument("--price", help="Required for LIMIT and STOP_LIMIT")
    parser.add_argument("--stop_price", help="Required for STOP_LIMIT only")
    parser.add_argument(
        "--working_type",
        default="CONTRACT_PRICE",
        help="Trigger source for STOP_LIMIT: CONTRACT_PRICE or MARK_PRICE",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive menu/prompt mode",
    )
    parser.add_argument(
        "--log_file",
        default="logs/trading_bot.log",
        help="Path to log file",
    )

    return parser


def print_header() -> None:
    print("\n" + "=" * 58)
    print(" BINANCE FUTURES TESTNET TRADING BOT ")
    print("=" * 58)


def prompt_nonempty(prompt_text: str, default: str | None = None) -> str:
    while True:
        if default:
            raw = input(f"{prompt_text} [{default}]: ").strip()
            value = raw if raw else default
        else:
            value = input(f"{prompt_text}: ").strip()

        if value:
            return value

        print("Input cannot be empty. Please try again.")


def prompt_menu(title: str, options: dict[str, str], default_key: str | None = None) -> str:
    while True:
        print(f"\n{title}")
        for key, value in options.items():
            print(f"  {key}. {value}")

        if default_key:
            choice = input(f"Choose an option [{default_key}]: ").strip()
            if not choice:
                choice = default_key
        else:
            choice = input("Choose an option: ").strip()

        if choice in options:
            return options[choice]

        print("Invalid choice. Please enter one of the listed numbers.")


def prompt_decimal(prompt_text: str, allow_blank: bool = False) -> str | None:
    while True:
        raw = input(f"{prompt_text}: ").strip()

        if allow_blank and raw == "":
            return None

        try:
            value = Decimal(raw)
            if value <= 0:
                print("Value must be greater than 0.")
                continue
            return raw
        except Exception:
            print("Please enter a valid positive number.")


def ask_yes_no(prompt_text: str, default_yes: bool = True) -> bool:
    suffix = "[Y/n]" if default_yes else "[y/N]"

    while True:
        raw = input(f"{prompt_text} {suffix}: ").strip().lower()

        if raw == "":
            return default_yes
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False

        print("Please answer with y/yes or n/no.")


def interactive_collect_inputs() -> dict:
    print_header()
    print("Interactive mode enabled.")
    print("Fill the order details below.\n")

    symbol = prompt_nonempty("Enter symbol", default="BTCUSDT").upper()
    side = prompt_menu("Select side", MENU_SIDES, default_key="1")
    order_type = prompt_menu("Select order type", MENU_ORDER_TYPES, default_key="1")
    quantity = prompt_decimal("Enter quantity")

    price = None
    stop_price = None
    working_type = "CONTRACT_PRICE"

    if order_type in {"LIMIT", "STOP_LIMIT"}:
        price = prompt_decimal("Enter limit price")

    if order_type == "STOP_LIMIT":
        stop_price = prompt_decimal("Enter stop/trigger price")
        working_type = prompt_menu(
            "Select trigger reference",
            MENU_WORKING_TYPES,
            default_key="1",
        )

    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
        "working_type": working_type,
    }


def should_use_interactive(args: argparse.Namespace) -> bool:
    if args.interactive:
        return True

    required_fields = [args.symbol, args.side, args.order_type, args.quantity]
    return not all(required_fields)


def print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price,
    stop_price,
    working_type: str,
) -> None:
    print("\n===== ORDER REQUEST SUMMARY =====")
    print(f"Symbol       : {symbol}")
    print(f"Side         : {side}")
    print(f"Order Type   : {order_type}")
    print(f"Quantity     : {quantity}")
    print(f"Price        : {price if price is not None else 'N/A'}")
    print(f"Stop Price   : {stop_price if stop_price is not None else 'N/A'}")
    print(f"Working Type : {working_type}")


def print_response_summary(summary: dict) -> None:
    print("\n===== ORDER RESPONSE DETAILS =====")
    print(f"Order Kind   : {summary.get('kind')}")
    print(f"Symbol       : {summary.get('symbol')}")
    print(f"ID           : {summary.get('id')}")
    print(f"Status       : {summary.get('status')}")
    print(f"Side         : {summary.get('side')}")
    print(f"Type         : {summary.get('type')}")
    print(f"Orig Qty     : {summary.get('origQty')}")
    print(f"Executed Qty : {summary.get('executedQty')}")
    print(f"Price        : {summary.get('price')}")
    print(f"Stop Price   : {summary.get('stopPrice')}")
    print(f"Avg Price    : {summary.get('avgPrice')}")
    print(f"TimeInForce  : {summary.get('timeInForce')}")
    print(f"Update Time  : {summary.get('updateTime')}")


def validate_and_prepare_inputs(args: argparse.Namespace) -> tuple:
    if should_use_interactive(args):
        raw = interactive_collect_inputs()
    else:
        raw = {
            "symbol": args.symbol,
            "side": args.side,
            "order_type": args.order_type,
            "quantity": args.quantity,
            "price": args.price,
            "stop_price": args.stop_price,
            "working_type": args.working_type,
        }

    return validate_cli_inputs(
        symbol=raw["symbol"],
        side=raw["side"],
        order_type=raw["order_type"],
        quantity=raw["quantity"],
        price=raw["price"],
        stop_price=raw["stop_price"],
        working_type=raw["working_type"],
    )


def main() -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logger(args.log_file)

    try:
        (
            symbol,
            side,
            order_type,
            quantity,
            price,
            stop_price,
            working_type,
        ) = validate_and_prepare_inputs(args)

        print_request_summary(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            working_type=working_type,
        )

        if should_use_interactive(args):
            if not ask_yes_no("\nProceed with this order?", default_yes=True):
                print("\nCancelled by user before order placement.")
                logger.info("User cancelled order before submission.")
                return 0

        client = BinanceFuturesClient()
        client.ping()
        client.get_account_info()
        print("\nPrivate auth successful")

        service = OrderService(client=client, logger=logger)

        response = service.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            working_type=working_type,
        )

        summary = service.summarize_order(response)
        print_response_summary(summary)

        print("\nSUCCESS: Order processed successfully.")
        logger.info("SUCCESS | summary=%s", summary)
        return 0

    except ValidationError as exc:
        print(f"\nFAILURE: Validation error -> {exc}")
        print("Tip: check symbol, quantity, price, and order-type specific fields.")
        logger.error("Validation error | %s", exc)
        return 1

    except ConfigurationError as exc:
        print(f"\nFAILURE: Configuration error -> {exc}")
        print("Tip: make sure BINANCE_API_KEY and BINANCE_API_SECRET are set in .env.")
        logger.error("Configuration error | %s", exc)
        return 1

    except BinanceClientError as exc:
        print(f"\nFAILURE: Binance API error -> {exc}")
        print("Tip: verify testnet credentials, symbol, notional size, and exchange constraints.")
        logger.error("Binance client error | %s", exc)
        return 1

    except TradingBotError as exc:
        print(f"\nFAILURE: Trading bot error -> {exc}")
        logger.error("Trading bot error | %s", exc)
        return 1

    except KeyboardInterrupt:
        print("\nFAILURE: Execution interrupted by user.")
        logger.warning("Execution interrupted by user.")
        return 1

    except Exception as exc:
        print(f"\nFAILURE: Unexpected error -> {exc}")
        logger.exception("Unexpected error")
        return 1


if __name__ == "__main__":
    sys.exit(main())