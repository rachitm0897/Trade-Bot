from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st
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

load_dotenv()


st.set_page_config(
    page_title="Trading Bot UI",
    page_icon="📈",
    layout="centered",
)

LOG_FILE = "logs/trading_bot.log"


def safe_decimal_str(value) -> str | None:
    if value is None or value == "":
        return None
    try:
        d = Decimal(str(value))
        if d <= 0:
            return None
        return str(d)
    except (InvalidOperation, ValueError):
        return None


def render_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price,
    stop_price,
    working_type: str,
) -> None:
    st.subheader("Order Request Summary")
    col1, col2 = st.columns(2)

    with col1:
        st.metric("Symbol", symbol)
        st.metric("Side", side)
        st.metric("Order Type", order_type)
        st.metric("Quantity", str(quantity))

    with col2:
        st.metric("Price", str(price) if price is not None else "N/A")
        st.metric("Stop Price", str(stop_price) if stop_price is not None else "N/A")
        st.metric("Working Type", working_type)


def render_response_summary(summary: dict) -> None:
    st.subheader("Order Response Details")

    data = {
        "Order Kind": summary.get("kind"),
        "Symbol": summary.get("symbol"),
        "ID": summary.get("id"),
        "Status": summary.get("status"),
        "Side": summary.get("side"),
        "Type": summary.get("type"),
        "Orig Qty": summary.get("origQty"),
        "Executed Qty": summary.get("executedQty"),
        "Price": summary.get("price"),
        "Stop Price": summary.get("stopPrice"),
        "Avg Price": summary.get("avgPrice"),
        "TimeInForce": summary.get("timeInForce"),
        "Update Time": summary.get("updateTime"),
    }

    st.json(data)


def tail_log_file(log_path: str, lines: int = 30) -> str:
    path = Path(log_path)
    if not path.exists():
        return "Log file not created yet."
    content = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    return "\n".join(content[-lines:])


def main() -> None:
    st.title("Binance Futures Testnet Trading Bot")
    st.caption("MARKET • LIMIT • STOP_LIMIT")

    with st.sidebar:
        st.header("About")
        st.write(
            "This UI sits on top of the same bot service layer used by the CLI. "
            "Because apparently one interface was not enough suffering."
        )
        st.code("streamlit run ui.py", language="bash")

        if st.button("Show Recent Logs"):
            st.session_state["show_logs"] = True

    with st.form("order_form"):
        col1, col2 = st.columns(2)

        with col1:
            symbol = st.text_input("Symbol", value="BTCUSDT").upper().strip()
            side = st.selectbox("Side", options=["BUY", "SELL"])
            order_type = st.selectbox(
                "Order Type",
                options=["MARKET", "LIMIT", "STOP_LIMIT"],
            )

        with col2:
            quantity = st.text_input("Quantity", value="0.002")
            working_type = st.selectbox(
                "Working Type",
                options=["CONTRACT_PRICE", "MARK_PRICE"],
                disabled=(order_type != "STOP_LIMIT"),
            )

        price = None
        stop_price = None

        if order_type in {"LIMIT", "STOP_LIMIT"}:
            price = st.text_input("Limit Price", value="90000")

        if order_type == "STOP_LIMIT":
            stop_price = st.text_input("Stop / Trigger Price", value="89000")

        submitted = st.form_submit_button("Place Order", use_container_width=True)

    if submitted:
        logger = setup_logger(LOG_FILE)

        try:
            raw_quantity = safe_decimal_str(quantity)
            raw_price = safe_decimal_str(price)
            raw_stop_price = safe_decimal_str(stop_price)

            if raw_quantity is None:
                raise ValidationError("Quantity must be a valid positive number.")

            if order_type in {"LIMIT", "STOP_LIMIT"} and raw_price is None:
                raise ValidationError("Price must be a valid positive number.")

            if order_type == "STOP_LIMIT" and raw_stop_price is None:
                raise ValidationError("Stop price must be a valid positive number.")

            (
                symbol_v,
                side_v,
                order_type_v,
                quantity_v,
                price_v,
                stop_price_v,
                working_type_v,
            ) = validate_cli_inputs(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=raw_quantity,
                price=raw_price,
                stop_price=raw_stop_price,
                working_type=working_type,
            )

            render_order_summary(
                symbol=symbol_v,
                side=side_v,
                order_type=order_type_v,
                quantity=quantity_v,
                price=price_v,
                stop_price=stop_price_v,
                working_type=working_type_v,
            )

            client = BinanceFuturesClient()
            client.ping()
            client.get_account_info()

            service = OrderService(client=client, logger=logger)

            response = service.place_order(
                symbol=symbol_v,
                side=side_v,
                order_type=order_type_v,
                quantity=quantity_v,
                price=price_v,
                stop_price=stop_price_v,
                working_type=working_type_v,
            )

            summary = service.summarize_order(response)
            st.success("Order processed successfully.")
            render_response_summary(summary)
            logger.info("UI SUCCESS | summary=%s", summary)

        except ValidationError as exc:
            st.error(f"Validation error: {exc}")
            logger.error("UI validation error | %s", exc)

        except ConfigurationError as exc:
            st.error(f"Configuration error: {exc}")
            st.info("Make sure BINANCE_API_KEY and BINANCE_API_SECRET are set in .env")
            logger.error("UI configuration error | %s", exc)

        except BinanceClientError as exc:
            st.error(f"Binance API error: {exc}")
            st.info(
                "Check credentials, symbol, quantity, price, minimum notional, and exchange rules."
            )
            logger.error("UI Binance client error | %s", exc)

        except TradingBotError as exc:
            st.error(f"Trading bot error: {exc}")
            logger.error("UI trading bot error | %s", exc)

        except Exception as exc:
            st.error(f"Unexpected error: {exc}")
            logger.exception("UI unexpected error")

    if st.session_state.get("show_logs"):
        st.subheader("Recent Logs")
        st.code(tail_log_file(LOG_FILE), language="text")


if __name__ == "__main__":
    main()