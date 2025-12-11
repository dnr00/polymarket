"""
Polymarket Order Book 조회 스크립트 (개선 버전)
YES/NO 양쪽 order book을 통합하여 실제 거래 가능한 가격대를 표시합니다.
"""

from py_clob_client.client import ClobClient

# 설정
YES_TOKEN_ID = "73916079699906389194973750600611907885736641148308464550611829122042479621960"
NO_TOKEN_ID = "111395431477341319990490806549685062184767317046913627686270380262287734089926"
DEPTH = 30

def format_usd(amount):
    """금액을 USD 형식으로 포맷"""
    return f"${amount:,.2f}"

def display_integrated_orderbook():
    """YES/NO 통합 order book 표시"""
    client = ClobClient("https://clob.polymarket.com")

    # Order books 가져오기
    yes_ob = client.get_order_book(YES_TOKEN_ID)
    no_ob = client.get_order_book(NO_TOKEN_ID)
    market_info = client.get_market(yes_ob.market)

    print("=" * 110)
    print(f"MARKET: {market_info['question']}")
    print(f"End Date: {market_info['end_date_iso']}")
    print("=" * 110)

    # Current prices
    for token in market_info['tokens']:
        print(f"{token['outcome']:>3} Current Price: {token['price']}")

    # YES 매수 가능 호가 (내가 YES를 살 수 있는 모든 방법)
    print("\n" + "=" * 110)
    print("📊 YES 매수 호가 (Buying YES - 가격 낮은 순)")
    print("=" * 110)
    print(f"{'YES Price':>10} | {'Source':>15} | {'Shares':>12} | {'USD':>12} | {'Cum. Shares':>12} | {'Cum. USD':>12}")
    print("-" * 110)

    yes_buy_offers = []

    # YES asks (직접 YES 구매)
    for ask in yes_ob.asks:
        yes_buy_offers.append({
            'price': float(ask.price),
            'shares': float(ask.size),
            'source': 'YES Ask'
        })

    # NO asks (NO를 사서 간접적 YES 구매)
    for ask in no_ob.asks:
        no_price = float(ask.price)
        yes_buy_offers.append({
            'price': 1.0 - no_price,
            'shares': float(ask.size),
            'source': f'NO Ask@{no_price:.2f}'
        })

    yes_buy_offers.sort(key=lambda x: x['price'])

    cum_shares = 0
    cum_usd = 0

    for offer in yes_buy_offers[:DEPTH]:
        price = offer['price']
        shares = offer['shares']
        source = offer['source']
        usd = price * shares

        cum_shares += shares
        cum_usd += usd

        print(f"{price:>10.4f} | {source:>15} | {shares:>12.2f} | {usd:>12.2f} | "
              f"{cum_shares:>12.2f} | {cum_usd:>12.2f}")

    # YES 매도 가능 호가
    print("\n" + "=" * 110)
    print("📊 YES 매도 호가 (Selling YES - 가격 높은 순)")
    print("=" * 110)
    print(f"{'YES Price':>10} | {'Source':>15} | {'Shares':>12} | {'USD':>12} | {'Cum. Shares':>12} | {'Cum. USD':>12}")
    print("-" * 110)

    yes_sell_offers = []

    # YES bids (직접 YES 판매)
    for bid in yes_ob.bids:
        yes_sell_offers.append({
            'price': float(bid.price),
            'shares': float(bid.size),
            'source': 'YES Bid'
        })

    # NO bids (NO를 팔아서 간접적 YES 판매)
    for bid in no_ob.bids:
        no_price = float(bid.price)
        yes_sell_offers.append({
            'price': 1.0 - no_price,
            'shares': float(bid.size),
            'source': f'NO Bid@{no_price:.2f}'
        })

    yes_sell_offers.sort(key=lambda x: x['price'], reverse=True)

    cum_shares = 0
    cum_usd = 0

    for offer in yes_sell_offers[:DEPTH]:
        price = offer['price']
        shares = offer['shares']
        source = offer['source']
        usd = price * shares

        cum_shares += shares
        cum_usd += usd

        print(f"{price:>10.4f} | {source:>15} | {shares:>12.2f} | {usd:>12.2f} | "
              f"{cum_shares:>12.2f} | {cum_usd:>12.2f}")

    # 스프레드 분석
    if yes_buy_offers and yes_sell_offers:
        best_buy = yes_buy_offers[0]['price']
        best_sell = yes_sell_offers[0]['price']
        spread = best_buy - best_sell

        print("\n" + "=" * 110)
        print("📈 SPREAD ANALYSIS")
        print("=" * 110)
        print(f"Best Buy Price  (내가 YES를 살 수 있는 최저가):  ${best_buy:.4f}")
        print(f"Best Sell Price (내가 YES를 팔 수 있는 최고가): ${best_sell:.4f}")
        print(f"Spread: ${spread:.4f} ({(spread/best_buy*100):.2f}%)")

    # 유동성 분석
    print("\n" + "=" * 110)
    print("💧 LIQUIDITY ANALYSIS (YES 매수 기준)")
    print("=" * 110)

    price_levels = [0.45, 0.48, 0.50, 0.52, 0.55, 0.60]

    for target_price in price_levels:
        total_shares = 0
        total_usd = 0

        for offer in yes_buy_offers:
            if offer['price'] <= target_price:
                total_shares += offer['shares']
                total_usd += offer['price'] * offer['shares']

        if total_shares > 0:
            avg_price = total_usd / total_shares
            print(f"${target_price:.2f} 이하로 구매 가능: {total_shares:>10.2f} shares "
                  f"(총 ${total_usd:>10.2f}, 평균: ${avg_price:.4f})")

    print("=" * 110)


if __name__ == "__main__":
    print("\n🔍 Fetching order book data...\n")
    display_integrated_orderbook()
