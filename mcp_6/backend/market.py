"""Share prices from the Massive market data API, or a simulator when no key is set.

Set MASSIVE_API_KEY to use live data. Without it, prices come from market_simulator
so the whole trading floor still runs out of the box.
"""

import logging
import os
import time

from dotenv import load_dotenv
from massive import RESTClient

from .market_simulator import simulated_price

load_dotenv(override=True)

_price_cache: dict[str, tuple[float, float]] = {}

PRICE_CACHE_TTL = 3600  # 60 minutes
logger = logging.getLogger(__name__)

massive_api_key = os.getenv("MASSIVE_API_KEY")


def _last_trade(client: RESTClient, symbol: str) -> float:
    return float(client.get_last_trade(symbol).price)


def _snapshot(client: RESTClient, symbol: str) -> float:
    snapshot = client.get_snapshot_ticker("stocks", symbol)
    return float(snapshot.min.close or snapshot.prev_day.close)


def _previous_close(client: RESTClient, symbol: str) -> float:
    return float(client.get_previous_close_agg(symbol)[0].close)


# Best price first, prior close last. Lower tier plans reject the earlier calls,
# so we remember the first tier that works and start there next time.
price_methods = [_previous_close]
plan_tier = 0


# def get_share_price(symbol: str) -> float:
#     """Return the current price for a symbol, from Massive or the simulator."""
#     if massive_api_key:
#         try:
#             return get_share_price_massive(symbol)
#         except Exception as e:
#             print(f"Massive API unavailable ({e}); using a simulated price")
#     return simulated_price(symbol)

def get_share_price(symbol: str) -> float:
    """Return the current price for a symbol, from Massive or the simulator."""
    if massive_api_key:
        try:
            return get_share_price_massive(symbol)
        except Exception as exc:
            logger.warning(
                "Massive API unavailable for %s (%s); "
                "using a simulated price",
                symbol,
                exc,
            )

    return simulated_price(symbol)

# def get_share_price_massive(symbol: str) -> float:
#     """Best price the plan allows, remembering the working tier to avoid repeat failures."""
#     global plan_tier
#     client = RESTClient(massive_api_key)
#     for tier in range(plan_tier, len(price_methods)):
#         try:
#             price = price_methods[tier](client, symbol)
#             plan_tier = tier
#             return price
#         except Exception:
#             continue
#     raise RuntimeError(f"No Massive price available for {symbol}")


def get_share_price_massive(symbol: str) -> float:
    symbol = symbol.strip().upper()

    now = time.time()

    cached = _price_cache.get(symbol)

    if cached:
        price, timestamp = cached

        if now - timestamp < PRICE_CACHE_TTL:
            logger.debug(
                "Using cached Massive price for %s: %.2f",
                symbol,
                price,
            )
            return price

    client = RESTClient(massive_api_key)

    errors = []

    for method in price_methods:
        try:
            price = method(client, symbol)

            if price is None or price <= 0:
                raise ValueError(
                    f"Invalid price returned: {price}"
                )

            _price_cache[symbol] = (
                price,
                now,
            )

            logger.info(
                "Massive price for %s: %.2f using %s",
                symbol,
                price,
                method.__name__,
            )

            return price

        except Exception as exc:
            logger.info(
                "Massive price method %s failed for %s: %s",
                method.__name__,
                symbol,
                exc,
            )

            errors.append(
                f"{method.__name__}: {exc}"
            )

    raise RuntimeError(
        f"No Massive price available for {symbol}. "
        f"Attempts: {'; '.join(errors)}"
    )


def is_market_open() -> bool:
    """Whether the US market is open; True on simulated data or if Massive is unreachable."""
    if not massive_api_key:
        return True
    try:
        client = RESTClient(massive_api_key)
        return client.get_market_status().market == "open"
    except Exception:
        return True
