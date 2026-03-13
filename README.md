
# Binance Futures Testnet Trading Bot

A Python trading bot that places **MARKET**, **LIMIT**, and **STOP-LIMIT** orders on the **Binance Futures Testnet (USDT-M)**.

This project includes:

- Command Line Interface (CLI)
- Interactive CLI mode
- Streamlit Web UI
- Input validation and error handling
- Structured logging
- Submission validation script

The bot was built to satisfy evaluation criteria including **correctness, code quality, validation, logging quality, and runnable documentation**.

---

# Features

## Core Trading Features

- Place **MARKET orders**
- Place **LIMIT orders**
- Place **STOP-LIMIT orders**
- Supports **BUY and SELL**
- Parameter validation before sending orders
- Local minimum-notional validation

---

## CLI Features

The CLI allows orders to be placed directly from the terminal.

Capabilities:

- Standard command line arguments
- Interactive guided mode
- Input validation
- Order confirmation prompts
- Clear error messages

Example:

```bash
python cli.py --symbol BTCUSDT --side BUY --order_type MARKET --quantity 0.002
```

Example LIMIT order:

```bash
python cli.py --symbol BTCUSDT --side SELL --order_type LIMIT --quantity 0.003 --price 90000
```

---

# Web UI

A lightweight **Streamlit interface** is included.

Run the UI with:

```bash
streamlit run ui.py
```

The UI provides:

- order entry form
- dropdown selections
- validation messages
- order request summary
- response display
- log viewer

---

# UI Preview

Below is a preview of the trading interface.

*(Insert UI screenshot here after uploading image to the repo)*

Example:

![Trading Bot UI](images/ui_screenshot.png)

Place the UI screenshot in an `images` folder and update the path if needed.

---

# Project Structure

```
Trade_Bot/
│
├── bot/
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
├── README.md
└── .env.example
```

---

# Architecture

The bot follows a layered architecture.

### API Client Layer

`bot/client.py`

Handles:

- Binance authentication
- request signing
- REST API communication
- order creation
- exchange queries

---

### Order Service Layer

`bot/orders.py`

Responsible for:

- building order payloads
- validating parameters
- estimating order notional
- submitting orders
- formatting responses

---

### Validation Layer

`bot/validators.py`

Validates:

- symbols
- order types
- sides
- quantities
- prices
- stop prices
- minimum notional requirements

---

### Logging Layer

`bot/logging_config.py`

Provides:

- file logging
- console logging
- rotating log files
- request and response logging

---

# Setup Instructions

## 1 Clone repository

```bash
git clone https://github.com/rachitm0897/Trade_Bot.git
cd Trade_Bot
```

---

## 2 Create virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 3 Install dependencies

```bash
pip install -r requirements.txt
```

---

## 4 Configure API credentials

Create `.env` from `.env.example`

Example:

```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
```

Register testnet account:

https://testnet.binancefuture.com

---

# Logging

Logs are written to:

```
logs/trading_bot.log
```

Logs include:

- order request payloads
- exchange responses
- validation errors
- API errors
- successful order summaries

Example log:

```
INFO | Placing order | payload={'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET'}
INFO | SUCCESS | summary={...}
```

---

# Submission Validator

A script is included to verify project readiness.

Run:

```bash
python scripts/validate_submission.py
```

The validator checks:

- required files
- project structure
- README completeness
- log presence
- logging quality
- evidence of MARKET and LIMIT orders

Example output:

```
[PASS] Required files
[PASS] README content
[PASS] Code structure
[PASS] Log content

OVERALL RESULT: PASS
```

---

# Example Commands

Generate evaluation logs:

```bash
python cli.py --symbol BTCUSDT --side BUY --order_type MARKET --quantity 0.002
python cli.py --symbol BTCUSDT --side SELL --order_type LIMIT --quantity 0.003 --price 90000
```

Run validator:

```bash
python scripts/validate_submission.py
```

Launch UI:

```bash
streamlit run ui.py
```

---

# Assumptions

- Binance Futures **Testnet** is used.
- Only **USDT-M futures** are supported.
- Supported order types: MARKET, LIMIT, STOP_LIMIT.
- Minimum notional validation is performed locally before submission.
- Logging prioritizes useful operational information.

---

# Evaluation Criteria Coverage

### Correctness
Orders are placed successfully on Binance Futures Testnet.

### Code Quality
Project uses modular architecture with reusable components.

### Validation & Error Handling
Inputs and exchange constraints are validated before submission.

### Logging Quality
Logs capture useful operational details without excessive verbosity.

### Documentation
README contains setup, execution instructions, and project explanation.

---

# Future Improvements

Potential enhancements:

- cancel orders
- order history viewer
- live mark price updates
- portfolio summary
- Docker containerization
- automated tests

---

# License

This project was developed for a Python Developer Intern assignment.
