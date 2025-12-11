# Polymarket Bot Configuration
import os
from dotenv import load_dotenv
load_dotenv()

# API Settings
POLYMARKET_API_URL = "https://clob.polymarket.com"
DATA_API_URL = "https://data-api.polymarket.com"
CHAIN_ID = 137  # Polygon mainnet

# Authentication (fill in your credentials)
PRIVATE_KEY = os.getenv("POLYMARKET_PRIVATE_KEY")  # Signing key (can be any wallet)
FUNDER_ADDRESS = "0x6100c3cf78F5a1e7D950933CD80D6b250BC046Ae"  # Proxy wallet with USDC
SIGNATURE_TYPE = 2  # 0: EOA, 1: Poly Proxy (Email/Magic), 2: Poly Proxy (MetaMask)

# Position API Settings (for auto-fetching market info)
USER_ADDRESS = "0x6100c3cf78F5a1e7D950933CD80D6b250BC046Ae"
EVENT_ID = "44955"  # Base token launch event
SIZE_THRESHOLD = 0.1
TARGET_END_DATE = "2026-06-30"  # 여러 만기일이 있을 때 선택 (None이면 첫 번째)

# Trading Settings
# Will be auto-populated from position API if empty
TARGET_MARKETS = []  # Leave empty to auto-fetch from your positions

# Trading Parameters (used when auto-fetching from positions)
MAX_PRICE = 0.5  # Buy if price <= this value
ORDER_AMOUNT = 1.0  # USD amount to buy per order (DEPRECATED - now uses orderbook size)

# Bot Settings
CHECK_INTERVAL = 10  # seconds between each check
MAX_ORDERS_PER_CYCLE = 3  # maximum number of orders to place per check cycle
DRY_RUN = False  # Set to False to enable actual trading
