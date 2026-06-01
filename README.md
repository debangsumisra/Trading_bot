# Binance Futures Testnet Trading Bot

A clean, minimal Python CLI application to place orders on the **Binance USDT-M Futures Testnet**.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET (bonus) |
| Sides | BUY and SELL |
| CLI | `argparse`-based with validation and helpful error messages |
| Logging | Structured logs to `logs/trading_bot.log` (rotating, 5 MB max) |
| Error handling | Validation errors, Binance API errors, network failures |
| Extra commands | `account` (balance), `open-orders` (list open orders) |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + formatted output
│   ├── validators.py      # Input validation functions
│   └── logging_config.py  # Rotating file + console log setup
├── cli.py                 # CLI entry point (argparse sub-commands)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth is the easiest option)
3. Click **API Key** → **Generate**
4. Copy your **API Key** and **Secret Key**

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Python 3.8+ required. No third-party Binance SDK needed — uses `requests` only.

### 3. Set Environment Variables

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

On Windows (PowerShell):
```powershell
$env:BINANCE_API_KEY = "your_api_key_here"
$env:BINANCE_API_SECRET = "your_api_secret_here"
```

---

## How to Run

### Place a MARKET order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

### Place a STOP_MARKET order (bonus)

```bash
python cli.py place --symbol ETHUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 2000
```

### Check account balance

```bash
python cli.py account
```

### List open orders

```bash
python cli.py open-orders --symbol BTCUSDT
# or all symbols:
python cli.py open-orders
```

### Full help

```bash
python cli.py --help
python cli.py place --help
```

---

## Example Output

```
────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
────────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────────
  Order ID      : 4609868489
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig. Qty     : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67423.50
────────────────────────────────────────────────────────────
  ✓ Order placed successfully!
```

---

## Logging

All activity is logged to `logs/trading_bot.log`:

- **DEBUG level** — full request params, raw API response bodies
- **INFO level** — order intent, success confirmation
- **ERROR level** — API errors (with code + message), validation failures, network issues

Console output is INFO+ only (clean). File logs are DEBUG+ (full detail).

Log files rotate at 5 MB with 3 backups kept.

---

## Assumptions

- **Testnet only** — the default base URL is `https://testnet.binancefuture.com`. Use `--base-url` to override.
- **Credentials via env vars** — no config files or command-line flags for secrets (security best practice).
- **USDT-M Futures** — all orders go to `/fapi/v1/order` (USDT-margined contracts).
- **Quantity precision** — the user is responsible for respecting the symbol's `LOT_SIZE` filter. The bot passes the value as-is; Binance will reject orders that violate precision rules.
- **Time in force** — defaults to `GTC` for LIMIT orders; override with `--time-in-force IOC` or `FOK`.

---

## Running Tests (manual)

To verify without real credentials, set dummy env vars and check validation errors:

```bash
export BINANCE_API_KEY="test"
export BINANCE_API_SECRET="test"

# Should print validation error (invalid side)
python cli.py place --symbol BTCUSDT --side HOLD --type MARKET --quantity 0.001

# Should print validation error (price required for LIMIT)
python cli.py place --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001
```
