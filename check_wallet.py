"""
Polymarket Wallet 정보 확인 스크립트
현재 설정된 지갑의 balance, allowance, 그리고 derived address를 확인합니다.
"""

import os
from dotenv import load_dotenv
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import BalanceAllowanceParams, AssetType
from eth_account import Account

load_dotenv()

PRIVATE_KEY = os.getenv("POLYMARKET_PRIVATE_KEY")
FUNDER_ADDRESS = "0x6100c3cf78F5a1e7D950933CD80D6b250BC046Ae"

if not PRIVATE_KEY:
    print("ERROR: POLYMARKET_PRIVATE_KEY not set in environment")
    exit(1)

print("=" * 80)
print("WALLET INFORMATION CHECK")
print("=" * 80)

# Derive address from private key
account = Account.from_key(PRIVATE_KEY)
derived_address = account.address

print(f"\nDerived Address from Private Key: {derived_address}")
print(f"Funder Address (Proxy Wallet):    {FUNDER_ADDRESS}")
print(f"Match: {derived_address.lower() == FUNDER_ADDRESS.lower()}")

print("\n" + "=" * 80)
print("TESTING DIFFERENT CONFIGURATIONS")
print("=" * 80)

# Test 1: EOA mode (signature_type=0)
print("\n[1] Testing EOA Mode (signature_type=0)")
try:
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=PRIVATE_KEY,
        chain_id=137,
        signature_type=0
    )
    client.set_api_creds(client.create_or_derive_api_creds())

    params = BalanceAllowanceParams(asset_type=AssetType.COLLATERAL, signature_type=0)
    balance_info = client.get_balance_allowance(params)
    print(f"   Balance: {balance_info['balance']} USDC")
    print(f"   Status: ✓ Connected successfully")
except Exception as e:
    print(f"   Status: ✗ Failed - {e}")

# Test 2: Proxy mode without funder (signature_type=1)
print("\n[2] Testing Proxy Mode WITHOUT funder (signature_type=1)")
try:
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=PRIVATE_KEY,
        chain_id=137,
        signature_type=1
    )
    client.set_api_creds(client.create_or_derive_api_creds())

    params = BalanceAllowanceParams(asset_type=AssetType.COLLATERAL, signature_type=1)
    balance_info = client.get_balance_allowance(params)
    print(f"   Balance: {balance_info['balance']} USDC")
    print(f"   Status: ✓ Connected successfully")
except Exception as e:
    print(f"   Status: ✗ Failed - {e}")

# Test 3: Proxy mode with funder (signature_type=1)
print("\n[3] Testing Proxy Mode WITH funder (signature_type=1)")
try:
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=PRIVATE_KEY,
        chain_id=137,
        signature_type=1,
        funder=FUNDER_ADDRESS
    )
    client.set_api_creds(client.create_or_derive_api_creds())

    params = BalanceAllowanceParams(asset_type=AssetType.COLLATERAL, signature_type=1)
    balance_info = client.get_balance_allowance(params)
    print(f"   Balance: {balance_info['balance']} USDC")
    print(f"   Status: ✓ Connected successfully")
except Exception as e:
    print(f"   Status: ✗ Failed - {e}")

# Test 4: Proxy mode with funder (signature_type=2)
print("\n[4] Testing Proxy Mode WITH funder (signature_type=2)")
try:
    client = ClobClient(
        host="https://clob.polymarket.com",
        key=PRIVATE_KEY,
        chain_id=137,
        signature_type=2,
        funder=FUNDER_ADDRESS
    )
    client.set_api_creds(client.create_or_derive_api_creds())

    params = BalanceAllowanceParams(asset_type=AssetType.COLLATERAL, signature_type=2)
    balance_info = client.get_balance_allowance(params)
    print(f"   Balance: {balance_info['balance']} USDC")
    print(f"   Status: ✓ Connected successfully")
except Exception as e:
    print(f"   Status: ✗ Failed - {e}")

print("\n" + "=" * 80)
print("RECOMMENDATION")
print("=" * 80)
print("""
If the derived address matches the funder address:
  → Use signature_type=0 (EOA mode) without funder parameter
  → Make sure you have USDC in this wallet

If they don't match (proxy wallet scenario):
  → The private key you're using needs to be registered with Polymarket
  → You may need to use the Polymarket website to add this signing key
  → Or use the private key that's already registered with your proxy wallet
""")
