"""
Candles + timeframes demo (no trades — data only).

Shows what Claude gets for analysis:
  * candles at ANY timeframe in seconds (60=M1, 300=M5, 3600=H1, 14400=H4)
  * SEVERAL timeframes fetched at once (Claude isn't limited to one screen)
  * a simple indicator computed in code (no chart drawing needed)
  * the live price stream

    $env:PO_SSID='42["auth",{...}]'     # DEMO SSID
    python example_candles.py
"""
import asyncio
import logging
import os

from cmp_server_pocket_option_2026 import AsyncPocketOption

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def sma(candles, period):
    """Simple moving average of closes — the kind of thing Claude computes itself."""
    closes = [c.close for c in candles]
    if len(closes) < period:
        return None
    return sum(closes[-period:]) / period


async def main() -> None:
    ssid = os.environ.get("PO_SSID")
    if not ssid:
        raise SystemExit("Set PO_SSID to a DEMO SSID first.")

    async with AsyncPocketOption(ssid) as po:
        # pick an active OTC currency asset
        asset = max(
            (a for a in po.assets(active_only=True) if a.is_otc and a.type == "currency"),
            key=lambda a: a.payout,
        )
        print(f"\nAsset: {asset.symbol} | payout {asset.payout}%")

        # --- several timeframes at once (M1, M5, H1) -----------------------
        timeframes = {"M1": 60, "M5": 300, "H1": 3600}
        results = await asyncio.gather(
            *(po.candles(asset.symbol, tf, count=50) for tf in timeframes.values())
        )
        print("\nLatest candle per timeframe:")
        for (name, tf), candles in zip(timeframes.items(), results, strict=True):
            last = candles[-1]
            trend = "up" if last.close >= last.open else "down"
            avg = sma(candles, 14)
            print(f"  {name:>3} ({tf:>5}s): O={last.open} H={last.high} L={last.low} "
                  f"C={last.close} [{trend}] | SMA14={avg:.5f}" if avg else
                  f"  {name:>3}: C={last.close} [{trend}]")

        # arbitrary custom expiration works too, e.g. 3:06 = 186s (if the asset allows it)
        print(f"\nAsset allows these durations (s): {asset.expirations}")
        print("Claude picks any of them as an integer number of seconds — "
              "e.g. 3 min 6 s -> 186.")

        # --- live price for a few seconds ---------------------------------
        print(f"\nLive price for {asset.symbol} (5s):")
        po.on_tick(lambda a, price, ts: print(f"  tick: {price}"))
        await po.subscribe(asset.symbol)
        await asyncio.sleep(5)
        print(f"\nLast price: {po.price(asset.symbol)}")


if __name__ == "__main__":
    asyncio.run(main())
