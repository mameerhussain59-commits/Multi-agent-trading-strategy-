from __future__ import annotations

import asyncio
from app.data import coingecko_markets, http, now
from app.models import Token


async def _dex_profiles() -> list[dict]:
    """Discover recently profiled/boosted DEX tokens from DexScreener public endpoints."""
    urls = (
        "https://api.dexscreener.com/token-profiles/latest/v1",
        "https://api.dexscreener.com/token-boosts/latest/v1",
    )
    async def get(url):
        try:
            response = await http.get(url)
            data = response.json()
            return data if isinstance(data, list) else []
        except Exception:
            return []
    batches = await asyncio.gather(*(get(url) for url in urls))
    out = []
    seen = set()
    for batch in batches:
        for row in batch:
            chain = str(row.get("chainId") or "").lower()
            address = str(row.get("tokenAddress") or "")
            key = (chain, address.lower())
            if chain and address and key not in seen:
                seen.add(key)
                out.append(row)
    return out


async def discover_universe(limit: int = 100) -> list[Token]:
    """Merge scored research, CoinGecko top-market-cap assets, and new DEX profiles.

    DEX-only assets are marked as discovery candidates; they are not automatically
    eligible for execution because spot exchange candles/order books are required.
    """
    tokens: dict[str, Token] = {}
    try:
        markets = await coingecko_markets(100)
        for rank, row in enumerate(markets[:100], 1):
            symbol = str(row.get("symbol") or "").upper()
            if not symbol:
                continue
            key = f"CG:{symbol}"
            tokens[key] = Token(
                symbol=symbol,
                name=row.get("name"),
                source="coingecko_top100",
                source_score=max(0.0, 100.0 - rank),
                source_url=f"https://www.coingecko.com/en/coins/{row.get('id')}" if row.get("id") else None,
            )
    except Exception:
        pass

    for row in await _dex_profiles():
        chain = str(row.get("chainId") or "").lower()
        address = str(row.get("tokenAddress") or "")
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        key = f"DEX:{chain}:{address.lower()}"
        tokens[key] = Token(
            symbol=symbol,
            name=row.get("name"),
            source=f"dexscreener:{chain}",
            source_score=50.0,
            source_url=f"https://dexscreener.com/{chain}/{address}" if chain and address else None,
        )

    return sorted(tokens.values(), key=lambda t: (t.source != "coingecko_top100", -(t.source_score or 0)))[:max(1, limit)]
