"""
Polymarket 마켓 검색 및 정보 조회 스크립트
포지션 없이도 원하는 마켓을 찾아 Token ID를 추출합니다.
"""

from py_clob_client.client import ClobClient
import json

def search_markets(keyword, limit=10):
    """키워드로 마켓 검색"""
    client = ClobClient("https://clob.polymarket.com")

    # Sampling markets API 사용
    try:
        markets = client.get_sampling_markets(limit=100)

        results = []
        for market in markets:
            question = market.get('question', '')
            if keyword.lower() in question.lower():
                results.append(market)
                if len(results) >= limit:
                    break

        return results
    except Exception as e:
        print(f"Error searching markets: {e}")
        return []


def get_market_by_condition_id(condition_id):
    """Condition ID로 마켓 상세 정보 조회"""
    client = ClobClient("https://clob.polymarket.com")

    try:
        market = client.get_market(condition_id)
        return market
    except Exception as e:
        print(f"Error getting market: {e}")
        return None


def display_market_info(market):
    """마켓 정보를 보기 좋게 출력"""
    print("="*100)
    print(f"Question: {market.get('question')}")
    print(f"Slug: {market.get('market_slug')}")
    print(f"Condition ID: {market.get('condition_id')}")
    print(f"End Date: {market.get('end_date_iso')}")
    print(f"Active: {market.get('active')}")
    print(f"Closed: {market.get('closed')}")
    print()

    tokens = market.get('tokens', [])
    if tokens:
        print("Tokens:")
        for token in tokens:
            print(f"  {token['outcome']}:")
            print(f"    Token ID: {token['token_id']}")
            print(f"    Price: {token['price']}")
            print(f"    Winner: {token.get('winner', False)}")
        print()

    print("="*100)

    # Config.py에 쓸 수 있는 형태로 출력
    if tokens and len(tokens) >= 2:
        yes_token = tokens[0] if tokens[0]['outcome'] == 'Yes' else tokens[1]
        no_token = tokens[1] if tokens[1]['outcome'] == 'No' else tokens[0]

        print("\nconfig.py에 추가할 내용:")
        print("-"*100)
        print(f"""
TARGET_MARKETS = [
    {{
        "name": "{market.get('question')}",
        "token_id": "{yes_token['token_id']}",
        "opposite_token_id": "{no_token['token_id']}",
        "side": "Yes",
        "max_price": 0.50,
        "order_amount": 10.0
    }}
]
        """)
        print("-"*100)


def main():
    print("\n🔍 Polymarket 마켓 검색\n")

    # 검색어 입력
    keyword = input("검색 키워드를 입력하세요 (예: bitcoin, trump, ethereum): ")

    if not keyword:
        print("키워드를 입력해주세요.")
        return

    print(f"\n'{keyword}' 검색 중...\n")

    results = search_markets(keyword, limit=20)

    if not results:
        print("검색 결과가 없습니다.")
        return

    print(f"검색 결과: {len(results)}개\n")

    # 결과 리스트 표시
    for i, market in enumerate(results, 1):
        print(f"[{i}] {market.get('question')}")
        print(f"    End: {market.get('end_date_iso')}")
        print(f"    Slug: {market.get('market_slug')}")
        print()

    # 상세 정보 선택
    choice = input("\n상세 정보를 볼 마켓 번호를 입력하세요 (Enter는 건너뛰기): ")

    if choice and choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(results):
            selected = results[idx]
            condition_id = selected.get('condition_id')

            if condition_id:
                print(f"\n마켓 정보 로딩 중...\n")
                market_detail = get_market_by_condition_id(condition_id)

                if market_detail:
                    display_market_info(market_detail)
                else:
                    print("마켓 정보를 가져올 수 없습니다.")
        else:
            print("잘못된 번호입니다.")


if __name__ == "__main__":
    main()
