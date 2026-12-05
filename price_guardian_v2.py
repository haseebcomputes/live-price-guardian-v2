import json
import time
import logging
import requests
from datetime import datetime

# 1. Production Logging Setup (Saves logs to both console and bot_activity.log)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler("bot_activity.log"), logging.StreamHandler()],
)


class LivePriceMonitor:
    def __init__(self, asset_id, target_price_usd):
        self.asset_id = asset_id
        self.target_price_usd = target_price_usd

    def fetch_live_price(self):
        url = "https://api.coingecko.com/api/v3/simple/price"

        try:
            response = requests.get(
                url, params={"ids": self.asset_id, "vs_currencies": "usd"}, timeout=10
            )
            response.raise_for_status()
            data = response.json()
            return data[self.asset_id]["usd"]
        except requests.exceptions.RequestException as e:
            logging.error(f"Network error while fetching {self.asset_id}: {e}")
            return None
        except KeyError:
            logging.error(f"Invalid asset ID in API response: {self.asset_id}")
            return None

    def evaluate(self):
        live_price = self.fetch_live_price()
        if live_price is None:
            return None

        diff = round(live_price - self.target_price_usd, 2)
        status = "BUY ALERT!" if live_price <= self.target_price_usd else "HOLD"

        logging.info(
            f"[{status}] {self.asset_id.upper()} | Live: ${live_price} | "
            f"Target: ${self.target_price_usd} | Diff: ${diff}"
        )

        return {
            "asset": self.asset_id,
            "live_price_usd": live_price,
            "target_price_usd": self.target_price_usd,
            "difference_usd": diff,
            "status": status,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }


class PriceHistoryManager:
    def __init__(self, filename="price_history.json"):
        self.filename = filename

    def append_records(self, new_records):
        try:
            with open(self.filename, "r") as f:
                history = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            history = []

        history.extend(new_records)
        with open(self.filename, "w") as f:
            json.dump(history, f, indent=4)
        logging.info(
            f"History updated in {self.filename}. Total records: {len(history)}"
        )


def run_bot(targets, cycles=3, interval_seconds=60):
    history_manager = PriceHistoryManager("price_history.json")
    logging.info("=== Live Price Guardian Bot v2.0 Started ===")

    for cycle in range(1, cycles + 1):
        logging.info(f"--- Monitoring Cycle {cycle} of {cycles} ---")
        cycle_results = []

        for monitor in targets:
            result = monitor.evaluate()
            if result:
                cycle_results.append(result)

        if cycle_results:
            history_manager.append_records(cycle_results)

        if cycle < cycles:
            time.sleep(interval_seconds)

    logging.info("=== Monitoring Session Completed ===")


if __name__ == "__main__":
    watchlist = [
        LivePriceMonitor("bitcoin", 55000),
        LivePriceMonitor("ethereum", 1500),
        LivePriceMonitor("solana", 65),
    ]
    run_bot(watchlist, cycles=3, interval_seconds=60)
