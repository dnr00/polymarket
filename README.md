# Polymarket Trading Bot

특정 가격 이하의 매도 호가를 자동으로 스캔하고 매수하는 Polymarket 거래 봇입니다.

## 주요 기능

- ✅ 포지션 API에서 자동으로 마켓 정보 로드
- ✅ 현재 시장가 근처의 실제 매도 호가만 스캔 (불필요한 양 끝단 호가 제외)
- ✅ 목표가 이하의 매도 호가 발견 시 해당 수량만큼 자동 매수
- ✅ 한 사이클에 여러 좋은 오퍼 발견 시 순차적 매수
- ✅ Dry run 모드로 테스트 가능

## 설치

```bash
pip install -r requirements.txt
```

환경변수 설정:
```bash
# .env 파일 생성
echo "POLYMARKET_PRIVATE_KEY=your_private_key_here" > .env
```

## 설정

### 1. 환경변수 (`.env` 파일)

```bash
POLYMARKET_PRIVATE_KEY=0x...  # 서명용 개인키
```

### 2. `config.py` 주요 설정

```python
# 인증 설정
FUNDER_ADDRESS = "0x..."      # Proxy wallet 주소 (USDC가 있는 곳)
SIGNATURE_TYPE = 2            # 0: EOA, 1: Poly Proxy/Email, 2: Poly Proxy/MetaMask
USER_ADDRESS = "0x..."        # 포지션 조회용 주소 (보통 FUNDER_ADDRESS와 동일)
EVENT_ID = "44955"            # 모니터링할 이벤트 ID

# 거래 설정
MAX_PRICE = 0.50              # 매수 최대 가격 (이 가격 이하만 매수)
CHECK_INTERVAL = 10           # 체크 주기 (초)
MAX_ORDERS_PER_CYCLE = 3      # 한 사이클에 최대 실행할 주문 수
DRY_RUN = True                # False로 변경하면 실제 거래 실행
```

## 작동 방식

1. **포지션 API 호출**: 설정된 `EVENT_ID`의 포지션 정보를 가져와 자동으로 마켓 설정
2. **Order Book 스캔**: 현재 시장가 ±10% 범위의 YES 매도 호가만 스캔
3. **기회 발견**: `MAX_PRICE` 이하의 매도 호가 발견 시 알림
4. **자동 매수**: 발견된 오퍼의 정확한 수량만큼 시장가 매수
5. **반복**: `CHECK_INTERVAL`마다 위 과정 반복

### 예시 로그

```
2025-12-11 09:50:22,082 - INFO - Will Base launch a token by June 30, 2026? - Current Yes price: 0.4800 (target: <= 0.5000)
2025-12-11 09:50:23,265 - INFO - 🎯 OPPORTUNITIES FOUND:
2025-12-11 09:50:23,267 - INFO -   $0.4800 - 14.96 shares ($7.18) via YES Ask
2025-12-11 09:50:23,267 - INFO -   $0.4900 - 6.66 shares ($3.26) via YES Ask
2025-12-11 09:50:23,267 - INFO - Total available: 21.62 shares for $10.44
2025-12-11 09:50:23,268 - INFO - Attempting to buy 14.96 shares at $0.4800 ($7.18)
```

## 실행

```bash
python3 trading_bot.py
```

종료: `Ctrl+C`

## 유틸리티 스크립트

### `check_wallet.py`
지갑 설정 확인 및 최적의 `SIGNATURE_TYPE` 찾기
```bash
python3 check_wallet.py
```

### `view_orderbook_v2.py`
현재 시장의 YES 매도/매수 호가 상세 조회
```bash
python3 view_orderbook_v2.py
```

### `get_positions.py`
보유 포지션 조회 및 손익 확인
```bash
python3 get_positions.py
```

## 인증 방식 설정

### Proxy Wallet (추천)
Polymarket에서 이메일/소셜 로그인으로 가입한 경우:

```python
SIGNATURE_TYPE = 2  # Poly Proxy (MetaMask)
FUNDER_ADDRESS = "0x..."  # Polymarket 프록시 지갑 주소
```

- 실제 자금은 `FUNDER_ADDRESS`에 있음
- `PRIVATE_KEY`는 서명용
- 자금 이동 없이 바로 거래 가능

### EOA (직접 지갑)
MetaMask 등 직접 지갑 사용 시:

```python
SIGNATURE_TYPE = 0  # EOA
# FUNDER_ADDRESS 불필요 (또는 PRIVATE_KEY와 동일한 주소)
```

- `PRIVATE_KEY`에 해당하는 지갑에 USDC 필요

## 로그

- **콘솔**: 실시간 로그 출력
- **`trading_bot.log`**: 모든 활동 기록
  - 가격 체크
  - 오퍼 발견
  - 거래 실행/실패 내역

## 주의사항

⚠️ **처음 사용 시**:
1. `DRY_RUN = True`로 설정하여 먼저 테스트
2. `check_wallet.py`로 올바른 `SIGNATURE_TYPE` 확인
3. 로그를 보며 예상대로 작동하는지 확인
4. 소액으로 먼저 테스트 거래

⚠️ **실제 거래 전 확인사항**:
- Polygon 네트워크에 충분한 USDC 잔액
- `FUNDER_ADDRESS`에 실제 자금 있는지 확인
- `MAX_PRICE` 설정이 의도한 대로인지 확인
- `MAX_ORDERS_PER_CYCLE` 너무 크지 않은지 확인 (자금 고갈 방지)

## 문제 해결

### `not enough balance / allowance` 에러
→ `check_wallet.py` 실행 후 올바른 `SIGNATURE_TYPE` 확인

### `invalid signature` 에러
→ `SIGNATURE_TYPE` 불일치. 2 (Poly Proxy/MetaMask) 시도

### `Balance: 0` 표시
→ `FUNDER_ADDRESS` 또는 `SIGNATURE_TYPE` 설정 확인

### Order book에 오퍼가 없음
→ 현재가 ±10% 범위 내에 매도 호가가 없는 상태. 정상입니다.

## 라이선스

MIT License
