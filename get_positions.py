"""
Polymarket 포지션 조회 스크립트
사용자의 현재 포지션과 손익을 확인합니다.
"""

import requests
import json
from typing import List, Dict, Optional


def get_positions(
    user_address: str,
    size_threshold: float = 0.1,
    event_id: Optional[str] = None
) -> List[Dict]:
    """
    Polymarket 포지션 조회

    Args:
        user_address: 사용자 지갑 주소 (또는 proxy wallet 주소)
        size_threshold: 최소 포지션 크기 (기본값: 0.1)
        event_id: 특정 이벤트 ID (선택사항)

    Returns:
        포지션 정보 리스트
    """
    base_url = "https://data-api.polymarket.com/positions"

    params = {
        "user": user_address,
        "sizeThreshold": size_threshold
    }

    if event_id:
        params["eventId"] = event_id

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching positions: {e}")
        return []


def display_positions(positions: List[Dict]):
    """포지션 정보를 보기 좋게 출력"""
    if not positions:
        print("No positions found.")
        return

    print(f"\n{'='*100}")
    print(f"Total Positions: {len(positions)}")
    print(f"{'='*100}\n")

    total_current_value = 0
    total_initial_value = 0
    total_pnl = 0

    for i, pos in enumerate(positions, 1):
        print(f"[{i}] {pos['title']}")
        print(f"    Event: {pos['eventSlug']}")
        print(f"    Outcome: {pos['outcome']} (vs {pos['oppositeOutcome']})")
        print(f"    Position Size: {pos['size']:.2f} shares")
        print(f"    Average Buy Price: ${pos['avgPrice']:.4f}")
        print(f"    Current Price: ${pos['curPrice']:.4f}")
        print(f"    Initial Value: ${pos['initialValue']:.2f}")
        print(f"    Current Value: ${pos['currentValue']:.2f}")
        print(f"    Cash P&L: ${pos['cashPnl']:.2f} ({pos['percentPnl']:.2f}%)")
        print(f"    Realized P&L: ${pos['realizedPnl']:.2f}")
        print(f"    Redeemable: {pos['redeemable']}")
        print(f"    End Date: {pos['endDate']}")
        print(f"    Token ID: {pos['asset']}")
        print(f"    Opposite Token ID: {pos['oppositeAsset']}")
        print(f"    Event ID: {pos['eventId']}")
        print()

        total_current_value += pos['currentValue']
        total_initial_value += pos['initialValue']
        total_pnl += pos['cashPnl']

    print(f"{'='*100}")
    print(f"TOTAL PORTFOLIO")
    print(f"{'='*100}")
    print(f"Initial Investment: ${total_initial_value:.2f}")
    print(f"Current Value: ${total_current_value:.2f}")
    print(f"Total P&L: ${total_pnl:.2f} ({(total_pnl/total_initial_value*100):.2f}%)")
    print(f"{'='*100}\n")


def export_to_json(positions: List[Dict], filename: str = "positions.json"):
    """포지션 정보를 JSON 파일로 저장"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(positions, f, indent=2, ensure_ascii=False)
    print(f"Positions exported to {filename}")


def get_token_ids_from_positions(positions: List[Dict]) -> Dict[str, Dict]:
    """
    포지션에서 Token ID 추출 (config.py에 쓸 수 있도록)

    Returns:
        {market_name: {yes_token_id, no_token_id}}
    """
    result = {}

    for pos in positions:
        market_name = pos['title']
        if market_name not in result:
            result[market_name] = {}

        if pos['outcome'] == 'Yes':
            result[market_name]['yes_token_id'] = pos['asset']
            result[market_name]['no_token_id'] = pos['oppositeAsset']
        else:
            result[market_name]['no_token_id'] = pos['asset']
            result[market_name]['yes_token_id'] = pos['oppositeAsset']

        result[market_name]['event_id'] = pos['eventId']
        result[market_name]['slug'] = pos['eventSlug']

    return result


if __name__ == "__main__":
    # 예시 사용법
    USER_ADDRESS = "0x6100c3cf78F5a1e7D950933CD80D6b250BC046Ae"  # 여기에 본인 주소 입력

    print("Fetching positions...")
    positions = get_positions(USER_ADDRESS)

    # 포지션 출력
    display_positions(positions)

    # JSON 파일로 저장
    if positions:
        export_to_json(positions)

        # Token ID 정보 출력 (config.py 설정용)
        print("\n" + "="*100)
        print("TOKEN IDs FOR CONFIG.PY")
        print("="*100)
        token_info = get_token_ids_from_positions(positions)
        for market_name, tokens in token_info.items():
            print(f"\nMarket: {market_name}")
            print(f"  YES Token ID: {tokens.get('yes_token_id')}")
            print(f"  NO Token ID: {tokens.get('no_token_id')}")
            print(f"  Event ID: {tokens.get('event_id')}")
