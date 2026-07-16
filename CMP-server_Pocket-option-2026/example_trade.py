"""
Quick end-to-end test of the high-level client against the live DEMO server.

Run it from the project root (next to the cmp_server_pocket_option_2026/ folder):

    $env:PO_SSID='42["auth",{...}]'     # a DEMO SSID (isDemo:1)
    python example_trade.py

It connects, prints your balance, shows a tradeable OTC asset, then places ONE
$1 trade and waits for the result. Demo money only — nothing real is risked.
"""
import asyncio
import logging
import os

from cmp_server_pocket_option_2026 import AsyncPocketOption

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


async def main() -> None:
    ssid = os.environ.get("PO_SSID")
    if not ssid:
        raise SystemExit("Set PO_SSID to a DEMO SSID first.")

    async with AsyncPocketOption(ssid) as po:
        # 1) balance
        balance = await po.get_balance()
        print(f"\nBalance: {balance.balance} ({'demo' if balance.is_demo else 'LIVE'})")

        # 2) pick an active OTC currency asset with a 60s option
        candidates = [
            a for a in po.assets(active_only=True)
            if a.is_otc and a.type == "currency" and 60 in a.expirations
        ]
        if not candidates:
            candidates = [a for a in po.assets(active_only=True) if a.expirations]
        asset = max(candidates, key=lambda a: a.payout)  # best payout
        print(f"Chosen asset: {asset.symbol} ({asset.name}) | payout {asset.payout}% "
              f"| expirations {asset.expirations[:6]}...")

        # 3) place ONE small trade and wait for the result
        expiration = 60 if 60 in asset.expirations else asset.expirations[0]
        print(f"\nPlacing 1$ CALL on {asset.symbol} for {expiration}s...")
        deal = await po.buy(asset.symbol, "call", amount=1, expiration=expiration)
        print(f"Opened: id={deal.id} at price {deal.open_price}, "
              f"potential profit {deal.profit} ({deal.percent_profit}%)")

        print(f"Waiting {expiration}s for the trade to close...")
        result = await po.result(deal)
        outcome = "WIN" if result.won else "LOSS"
        print(f"\nResult: {outcome} | profit {result.profit} | "
              f"open {result.open_price} -> close {result.close_price}")

        # 4) balance after
        print(f"Balance now: {po.balance.balance}")


if __name__ == "__main__":
    asyncio.run(main())
