"""
Polymarket Order Book 조회 스크립트
특정 마켓의 매수/매도 호가 정보를 상세하게 표시합니다.
"""

import os
from dotenv import load_dotenv
from py_clob_client.client import ClobClient

load_dotenv()

# 설정
TOKEN_ID = "73916079699906389194973750600611907885736641148308464550611829122042479621960"  # YES token
DEPTH = 20  # 표시할 호가 depth

def format_usd(amount):
    """금액을 USD 형식으로 포맷"""
    return f"${amount:,.2f}"

def display_orderbook(token_id, depth=10):
    """Order book을 보기 좋게 출력"""
    client = ClobClient("https://clob.polymarket.com")

    # Market 정보 가져오기
    try:
        # condition_id를 통해 market 정보 조회
        order_book = client.get_order_book(token_id)

        # Market ID로 상세 정보 조회
        market_info = client.get_market(order_book.market)

        print("=" * 100)
        print(f"MARKET: {market_info['question']}")
        print(f"End Date: {market_info['end_date_iso']}")
        print("=" * 100)

        # YES/NO token 정보
        for token in market_info['tokens']:
            if token['token_id'] == token_id:
                print(f"\nViewing: {token['outcome']} side")
                print(f"Current Market Price: {token['price']}")
                break

        print("\n" + "=" * 100)
        print("ORDER BOOK")
        print("=" * 100)

        # 매도 호가 (Asks) - 내가 살 수 있는 가격
        print("\n📊 ASKS (Sell Orders - 내가 매수할 수 있는 가격)")
        print("-" * 100)
        print(f"{'Price':>10} | {'Shares':>15} | {'USD Value':>15} | {'Cumulative Shares':>20} | {'Cumulative USD':>15}")
        print("-" * 100)

        cumulative_shares = 0
        cumulative_usd = 0

        # Asks는 가격 오름차순 (최저가부터)
        for i, ask in enumerate(order_book.asks[:depth]):
            price = float(ask.price)
            shares = float(ask.size)
            usd_value = price * shares

            cumulative_shares += shares
            cumulative_usd += usd_value

            print(f"{price:>10.4f} | {shares:>15.2f} | {format_usd(usd_value):>15} | "
                  f"{cumulative_shares:>20.2f} | {format_usd(cumulative_usd):>15}")

        print("\n" + "=" * 100)

        # 매수 호가 (Bids) - 내가 팔 수 있는 가격
        print("\n📊 BIDS (Buy Orders - 내가 매도할 수 있는 가격)")
        print("-" * 100)
        print(f"{'Price':>10} | {'Shares':>15} | {'USD Value':>15} | {'Cumulative Shares':>20} | {'Cumulative USD':>15}")
        print("-" * 100)

        cumulative_shares = 0
        cumulative_usd = 0

        # Bids는 가격 내림차순 (최고가부터)
        for i, bid in enumerate(order_book.bids[:depth]):
            price = float(bid.price)
            shares = float(bid.size)
            usd_value = price * shares

            cumulative_shares += shares
            cumulative_usd += usd_value

            print(f"{price:>10.4f} | {shares:>15.2f} | {format_usd(usd_value):>15} | "
                  f"{cumulative_shares:>20.2f} | {format_usd(cumulative_usd):>15}")

        print("\n" + "=" * 100)

        # 스프레드 계산
        if order_book.asks and order_book.bids:
            best_ask = float(order_book.asks[0].price)
            best_bid = float(order_book.bids[0].price)
            spread = best_ask - best_bid
            spread_pct = (spread / best_ask) * 100

            print("\n📈 SPREAD ANALYSIS")
            print(f"Best Ask (최저 매도가): {best_ask:.4f}")
            print(f"Best Bid (최고 매수가): {best_bid:.4f}")
            print(f"Spread: {spread:.4f} ({spread_pct:.2f}%)")

        # 유동성 분석
        print("\n💧 LIQUIDITY ANALYSIS")

        # 특정 가격대별 유동성
        price_levels = [0.45, 0.48, 0.50, 0.52, 0.55]

        for target_price in price_levels:
            total_shares = 0
            total_usd = 0

            for ask in order_book.asks:
                price = float(ask.price)
                if price <= target_price:
                    shares = float(ask.size)
                    total_shares += shares
                    total_usd += price * shares
                else:
                    break

            if total_shares > 0:
                avg_price = total_usd / total_shares
                print(f"  ${target_price:.2f} 이하: {total_shares:,.2f} shares "
                      f"({format_usd(total_usd)}, avg price: ${avg_price:.4f})")

        print("=" * 100)

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("\nFetching order book data...\n")
    display_orderbook(TOKEN_ID, depth=DEPTH)
