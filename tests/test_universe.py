import pytest

from app import universe


@pytest.mark.asyncio
async def test_discover_universe_includes_top100_and_dex_candidates(monkeypatch):
    async def fake_markets(limit):
        return [
            {"symbol": "btc", "name": "Bitcoin", "id": "bitcoin"},
            {"symbol": "eth", "name": "Ethereum", "id": "ethereum"},
        ]

    async def fake_profiles():
        return [
            {"chainId": "solana", "tokenAddress": "So111", "symbol": "MEME", "name": "Meme"},
            {"chainId": "base", "tokenAddress": "0x123", "symbol": "BASE", "name": "Base"},
        ]

    monkeypatch.setattr(universe, "coingecko_markets", fake_markets)
    monkeypatch.setattr(universe, "_dex_profiles", fake_profiles)

    tokens = await universe.discover_universe(100)
    sources = {t.source for t in tokens}
    symbols = {t.symbol for t in tokens}

    assert {"BTC", "ETH", "MEME", "BASE"} <= symbols
    assert "coingecko_top100" in sources
    assert "dexscreener:solana" in sources
    assert "dexscreener:base" in sources


@pytest.mark.asyncio
async def test_discover_universe_caps_requested_results(monkeypatch):
    async def fake_markets(limit):
        return [{"symbol": f"T{i}", "name": f"Token {i}", "id": f"token-{i}"} for i in range(20)]

    async def fake_profiles():
        return []

    monkeypatch.setattr(universe, "coingecko_markets", fake_markets)
    monkeypatch.setattr(universe, "_dex_profiles", fake_profiles)

    assert len(await universe.discover_universe(5)) == 5
