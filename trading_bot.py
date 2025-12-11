"""
Polymarket Trading Bot
Monitors specified markets and buys YES/NO positions when price conditions are met.
"""

import time
import logging
import requests
from datetime import datetime
from typing import Dict, List, Optional
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import MarketOrderArgs, OrderType, BalanceAllowanceParams, AssetType

import config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class PolymarketTradingBot:
    def __init__(self):
        """Initialize the trading bot with Polymarket client."""
        self.client = None
        self.running = False
        self.markets = []
        self.fetch_markets_from_positions()
        self.initialize_client()

    def initialize_client(self):
        """Initialize Polymarket CLOB client with authentication."""
        try:
            if config.DRY_RUN:
                logger.info("Running in DRY RUN mode - no actual trades will be executed")
                # Read-only client for dry run
                self.client = ClobClient(config.POLYMARKET_API_URL)
            else:
                # Authenticated client for live trading
                client_params = {
                    "host": config.POLYMARKET_API_URL,
                    "key": config.PRIVATE_KEY,
                    "chain_id": config.CHAIN_ID,
                    "signature_type": config.SIGNATURE_TYPE
                }

                # Add funder address if using proxy wallet
                if hasattr(config, 'FUNDER_ADDRESS') and config.FUNDER_ADDRESS:
                    client_params["funder"] = config.FUNDER_ADDRESS
                    logger.info(f"Using Proxy Wallet mode with funder: {config.FUNDER_ADDRESS}")
                else:
                    logger.info("Using EOA mode")

                self.client = ClobClient(**client_params)

                # Set API credentials
                self.client.set_api_creds(self.client.create_or_derive_api_creds())
                logger.info("Authenticated client initialized successfully")

                # Update allowance for USDC (COLLATERAL)
                self.update_allowance()

            # Test connection
            server_time = self.client.get_server_time()
            logger.info(f"Connected to Polymarket. Server time: {server_time}")

        except Exception as e:
            logger.error(f"Failed to initialize client: {e}")
            raise

    def update_allowance(self):
        """Update USDC allowance for trading."""
        try:
            # First check current balance and allowance
            logger.info("Checking current balance and allowance...")
            params = BalanceAllowanceParams(
                asset_type=AssetType.COLLATERAL,
                signature_type=config.SIGNATURE_TYPE
            )

            current = self.client.get_balance_allowance(params)
            logger.info(f"Current balance/allowance: {current}")

            # Update allowance
            logger.info("Updating USDC allowance...")
            result = self.client.update_balance_allowance(params)
            logger.info(f"Allowance update result: {result}")

            # Check again after update
            updated = self.client.get_balance_allowance(params)
            logger.info(f"Updated balance/allowance: {updated}")

        except Exception as e:
            logger.error(f"Error managing allowance: {e}")
            logger.error("Please ensure you have USDC in your wallet and the contract is approved")
            raise

    def fetch_markets_from_positions(self):
        """Fetch market information from position API and populate markets list."""
        try:
            url = f"{config.DATA_API_URL}/positions"
            params = {
                "user": config.USER_ADDRESS,
                "sizeThreshold": config.SIZE_THRESHOLD,
                "eventId": config.EVENT_ID
            }

            logger.info(f"Fetching positions from {url}...")
            response = requests.get(url, params=params)
            response.raise_for_status()
            positions = response.json()

            if not positions:
                logger.warning("No positions found for the specified event")
                if config.TARGET_MARKETS:
                    logger.info("Using manually configured TARGET_MARKETS")
                    self.markets = config.TARGET_MARKETS
                return

            # Select position by end date if specified
            selected_pos = None
            if hasattr(config, 'TARGET_END_DATE') and config.TARGET_END_DATE:
                for pos in positions:
                    if pos['endDate'] == config.TARGET_END_DATE:
                        selected_pos = pos
                        logger.info(f"Selected market with end date: {config.TARGET_END_DATE}")
                        break

                if not selected_pos:
                    logger.warning(f"No position found with end date {config.TARGET_END_DATE}")
                    logger.info(f"Available end dates: {[p['endDate'] for p in positions]}")
                    selected_pos = positions[0]
                    logger.info(f"Using first position: {selected_pos['endDate']}")
            else:
                selected_pos = positions[0]
                logger.info(f"No TARGET_END_DATE specified, using first position")

            pos = selected_pos

            # Auto-configure market based on position data
            market_config = {
                "name": pos['title'],
                "token_id": pos['asset'],  # YES token
                "opposite_token_id": pos['oppositeAsset'],  # NO token
                "side": pos['outcome'],  # "Yes" or "No"
                "event_id": pos['eventId'],
                "current_price": pos['curPrice'],
                "avg_price": pos['avgPrice'],
                "position_size": pos['size'],
                # Use config values for trading parameters
                "max_price": config.MAX_PRICE,
                "order_amount": config.ORDER_AMOUNT
            }

            self.markets = [market_config]

            logger.info("="*60)
            logger.info("Auto-configured market from position:")
            logger.info(f"  Market: {market_config['name']}")
            logger.info(f"  Current Position: {pos['size']:.2f} shares @ ${pos['avgPrice']:.4f}")
            logger.info(f"  Current Price: ${pos['curPrice']:.4f}")
            logger.info(f"  Token ID ({pos['outcome']}): {market_config['token_id']}")
            logger.info(f"  Opposite Token ID ({pos['oppositeOutcome']}): {market_config['opposite_token_id']}")
            logger.info(f"  Trading Config: Buy {market_config['side']} if price <= ${market_config['max_price']:.4f}")
            logger.info("="*60)

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch positions from API: {e}")
            if config.TARGET_MARKETS:
                logger.info("Falling back to manually configured TARGET_MARKETS")
                self.markets = config.TARGET_MARKETS
            else:
                logger.error("No TARGET_MARKETS configured and position API failed")
                raise
        except Exception as e:
            logger.error(f"Error processing position data: {e}")
            if config.TARGET_MARKETS:
                self.markets = config.TARGET_MARKETS
            else:
                raise

    def get_orderbook_near_price(self, yes_token_id: str, no_token_id: str, max_price: float):
        """
        Get YES token ask orders (sell offers) near the target price range.
        Returns list of YES buy-able offers sorted by price.

        Args:
            yes_token_id: YES token ID
            no_token_id: NO token ID (not used, kept for compatibility)
            max_price: Maximum price we're willing to pay

        Returns:
            List of dicts with 'price', 'shares', 'source'
        """
        try:
            # Get current market price for reference
            price_response = self.client.get_price(yes_token_id, "SELL")
            if not price_response:
                return []

            current_price = float(price_response['price'])

            # Define price range: current price ± 10%, but within max_price
            price_range_low = max(0.01, current_price - 0.10)
            price_range_high = min(max_price, current_price + 0.10)

            logger.debug(f"Scanning YES asks in range ${price_range_low:.4f} - ${price_range_high:.4f}")

            # Get YES order book only
            yes_ob = self.client.get_order_book(yes_token_id)

            buy_offers = []

            # YES asks only (direct YES purchase from sell orders)
            for ask in yes_ob.asks:
                price = float(ask.price)
                if price_range_low <= price <= price_range_high:
                    buy_offers.append({
                        'price': price,
                        'shares': float(ask.size),
                        'source': 'YES Ask'
                    })

            # Sort by price (lowest first)
            buy_offers.sort(key=lambda x: x['price'])

            return buy_offers

        except Exception as e:
            logger.error(f"Error getting orderbook: {e}")
            return []

    def place_buy_order(self, market_config: Dict) -> bool:
        """
        Place a buy order for the given market configuration.

        Args:
            market_config: Market configuration dictionary

        Returns:
            True if order placed successfully, False otherwise
        """
        token_id = market_config['token_id']
        amount = market_config['order_amount']

        if config.DRY_RUN:
            logger.info(f"[DRY RUN] Would place buy order: {market_config['name']} - "
                       f"{market_config['side']} for ${amount}")
            return True

        try:
            # Check balance before placing order
            balance_params = BalanceAllowanceParams(
                asset_type=AssetType.COLLATERAL,
                signature_type=config.SIGNATURE_TYPE
            )
            balance_info = self.client.get_balance_allowance(balance_params)
            logger.info(f"Current balance info before order: {balance_info}")

            # Create market order (buy immediately at current price)
            order = MarketOrderArgs(
                token_id=token_id,
                amount=amount,
                side="BUY"
            )

            signed_order = self.client.create_market_order(order)
            response = self.client.post_order(signed_order, OrderType.FOK)

            logger.info(f"Buy order placed successfully: {market_config['name']} - "
                       f"{market_config['side']} for ${amount}")
            logger.debug(f"Order response: {response}")
            return True

        except Exception as e:
            logger.error(f"Failed to place order for {market_config['name']}: {e}")
            logger.error(f"Order details - Token: {token_id}, Amount: ${amount}")
            return False

    def check_market(self, market_config: Dict):
        """
        Check a single market for trading opportunities.
        Scans orderbook and buys all offers at or below max_price.

        Args:
            market_config: Market configuration dictionary
        """
        name = market_config['name']
        yes_token_id = market_config['token_id']
        no_token_id = market_config['opposite_token_id']
        side = market_config['side']
        max_price = market_config['max_price']

        logger.debug(f"Checking market: {name} ({side})")

        # Get current price for reference
        price_response = self.client.get_price(yes_token_id, "SELL")
        if not price_response:
            logger.warning(f"Could not get price for {name}")
            return

        current_price = float(price_response['price'])
        logger.info(f"{name} - Current {side} price: {current_price:.4f} (target: <= {max_price:.4f})")

        # Get orderbook near current price
        buy_offers = self.get_orderbook_near_price(yes_token_id, no_token_id, max_price)

        if not buy_offers:
            logger.debug(f"No offers found in price range")
            return

        # Filter offers at or below max_price
        good_offers = [offer for offer in buy_offers if offer['price'] <= max_price]

        if not good_offers:
            logger.debug(f"No offers at or below ${max_price:.4f}")
            return

        # Show available offers
        logger.info(f"🎯 OPPORTUNITIES FOUND:")
        total_shares = 0
        total_usd = 0
        for offer in good_offers:
            usd_value = offer['price'] * offer['shares']
            total_shares += offer['shares']
            total_usd += usd_value
            logger.info(f"  ${offer['price']:.4f} - {offer['shares']:.2f} shares "
                       f"(${usd_value:.2f}) via {offer['source']}")

        logger.info(f"Total available: {total_shares:.2f} shares for ${total_usd:.2f}")

        # Buy the best offer(s)
        for offer in good_offers[:config.MAX_ORDERS_PER_CYCLE]:
            # Calculate USD amount for this specific offer
            usd_amount = offer['price'] * offer['shares']

            # Update market config with specific order details
            order_config = market_config.copy()
            order_config['order_amount'] = usd_amount
            order_config['target_price'] = offer['price']
            order_config['target_shares'] = offer['shares']

            logger.info(f"Attempting to buy {offer['shares']:.2f} shares at ${offer['price']:.4f} "
                       f"(${usd_amount:.2f})")

            self.place_buy_order(order_config)

            # Small delay between orders
            time.sleep(1)

    def run(self):
        """Main bot loop - continuously monitor markets."""
        self.running = True
        logger.info("=" * 60)
        logger.info("Polymarket Trading Bot Started")
        logger.info(f"Monitoring {len(self.markets)} market(s)")
        logger.info(f"Check interval: {config.CHECK_INTERVAL} seconds")
        logger.info(f"Dry run mode: {config.DRY_RUN}")
        logger.info("=" * 60)

        try:
            while self.running:
                logger.info(f"\n--- Check cycle at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")

                # Check each configured market
                for market_config in self.markets:
                    try:
                        self.check_market(market_config)
                    except Exception as e:
                        logger.error(f"Error checking market {market_config['name']}: {e}")

                # Wait before next check
                logger.debug(f"Sleeping for {config.CHECK_INTERVAL} seconds...")
                time.sleep(config.CHECK_INTERVAL)

        except KeyboardInterrupt:
            logger.info("\nBot stopped by user (Ctrl+C)")
        except Exception as e:
            logger.error(f"Unexpected error in main loop: {e}")
        finally:
            self.running = False
            logger.info("Bot shutdown complete")

    def stop(self):
        """Stop the bot."""
        logger.info("Stopping bot...")
        self.running = False


def main():
    """Entry point for the trading bot."""
    bot = PolymarketTradingBot()
    bot.run()


if __name__ == "__main__":
    main()
