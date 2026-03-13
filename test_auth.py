import os
from dotenv import load_dotenv

from bot.client import BinanceFuturesClient

load_dotenv()

print("KEY loaded   :", bool(os.getenv("BINANCE_API_KEY")))
print("SECRET loaded:", bool(os.getenv("BINANCE_API_SECRET")))
print("KEY prefix   :", os.getenv("BINANCE_API_KEY", "")[:8])

client = BinanceFuturesClient()
result = client.test_private_auth()

print("AUTH OK")
# print(result)