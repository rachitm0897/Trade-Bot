# Binance Futures Testnet Trading Bot
A Python trading bot that places MARKET, LIMIT, and STOP-LIMIT orders on the Binance Futures Testnet (USDT-M).

The project includes:

Command Line Interface (CLI)

Interactive CLI mode

Web UI (Streamlit)

Validation and error handling

Structured logging

Submission validator script

The bot is designed to satisfy the assignment requirements for correctness, code quality, validation, logging, and runnable instructions.

Features
Core features

Place MARKET orders

Place LIMIT orders

Place STOP-LIMIT orders (bonus feature)

Support BUY and SELL

Input validation for all parameters

Structured logging

Clean project architecture

CLI features

Standard command-line arguments

Interactive mode with menus

Validation messages and retry prompts

Order confirmation before execution

Web UI

A lightweight Streamlit UI that allows:

Order placement through a form

Real-time request summary

Response display

Viewing recent log output

Running submission validation from UI

Project Structure
trading_bot/
│
├── bot/
│   ├── __init__.py
│   ├── client.py
│   ├── exceptions.py
│   ├── logging_config.py
│   ├── orders.py
│   └── validators.py
│
├── logs/
│   └── trading_bot.log
│
├── scripts/
│   └── validate_submission.py
│
├── cli.py
├── ui.py
├── requirements.txt
├── .env.example
└── README.md
Architecture

The project separates responsibilities into layers.

API Client Layer

bot/client.py

Handles all Binance API communication:

authentication

signing requests

REST calls

order creation

order queries

Order Service Layer

bot/orders.py

Implements trading logic:

building order payloads

validating quantities and prices

computing estimated notional

placing orders

returning standardized order summaries

Validation Layer

bot/validators.py

Responsible for:

validating CLI inputs

symbol normalization

side/order type validation

quantity and price parsing

exchange filter enforcement

minimum notional validation

Logging Layer

bot/logging_config.py

Provides a reusable logger that:

logs to file

logs to console

rotates log files

records requests and responses

Interfaces

Two interfaces use the same service layer:

CLI

cli.py

Web UI

ui.py
Setup
1. Clone repository
git clone <your-repo-url>
cd trading_bot
2. Create virtual environment
Windows
python -m venv .venv
.venv\Scripts\activate
Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
3. Install dependencies
pip install -r requirements.txt
4. Configure API credentials

Copy:

.env.example

to:

.env

Then add your Binance Futures Testnet credentials.

Example:

BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret

Testnet registration:

https://testnet.binancefuture.com

Running the Bot
CLI mode

Example MARKET order

python cli.py --symbol BTCUSDT --side BUY --order_type MARKET --quantity 0.002

Example LIMIT order

python cli.py --symbol BTCUSDT --side SELL --order_type LIMIT --quantity 0.003 --price 90000

Example STOP-LIMIT order

python cli.py --symbol BTCUSDT --side BUY --order_type STOP_LIMIT --quantity 0.003 --price 95000 --stop_price 94000
Interactive CLI mode

Run:

python cli.py --interactive

This launches a guided CLI with:

menus

prompts

validation messages

confirmation before order submission

Web UI

Run:

streamlit run ui.py

The UI provides:

order entry form

dropdown menus

validation messages

order summary

response display

log viewer

Logging

Logs are written to:

logs/trading_bot.log

The log includes:

validated order parameters

API request payloads

API responses

validation failures

API errors

successful order summaries

Example log entry:

INFO | Placing order | payload={'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET'}
INFO | Order placed | response={...}
INFO | SUCCESS | summary={...}

Logs are intentionally concise and useful for debugging.

Submission Validator

A validation script is included to check if the project meets the assignment expectations.

Run:

python scripts/validate_submission.py

It checks:

required files exist

README completeness

project structure

requirements file

presence of log file

log file contains MARKET and LIMIT orders

logging quality

Example output:

[PASS] Required files
[PASS] README content
[PASS] Code structure
[PASS] Log content
[PASS] Logging quality

OVERALL RESULT: PASS
Minimum Notional Handling

Binance Futures enforces a minimum order notional.

Example error:

Order's notional must be no smaller than 100

The bot performs local validation before submitting the order.

Estimated notional:

LIMIT order  = quantity × price
MARKET order = quantity × mark price

If the estimated value is below the threshold, the bot raises a validation error before sending the request.

Example Commands

Generate logs required for evaluation:

python cli.py --symbol BTCUSDT --side BUY --order_type MARKET --quantity 0.002
python cli.py --symbol BTCUSDT --side SELL --order_type LIMIT --quantity 0.003 --price 90000

Run validation:

python scripts/validate_submission.py

Launch UI:

streamlit run ui.py
Assumptions

Binance Futures Testnet is used.

Only USDT-M Futures are supported.

MARKET, LIMIT, and STOP_LIMIT order types are implemented.

STOP_LIMIT orders use trigger price and limit price.

Minimum notional validation is performed locally.

Logging prioritizes useful information over verbosity.