from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "olist"
OUT = ROOT / "data" / "processed" / "olist_order_level.csv"


def find_csv(fragment: str) -> Path:
    matches = sorted(RAW.rglob(f"*{fragment}*.csv"))
    if not matches:
        raise FileNotFoundError(
            f"Could not find a CSV containing '{fragment}' under {RAW}. "
            "Run python scripts/download_olist.py first."
        )
    return matches[0]


def main() -> None:
    orders = pd.read_csv(find_csv("orders_dataset"))
    items = pd.read_csv(find_csv("order_items_dataset"))
    reviews = pd.read_csv(find_csv("order_reviews_dataset"))
    customers = pd.read_csv(find_csv("customers_dataset"))

    item_agg = (
        items.assign(order_value=items["price"] + items["freight_value"])
        .groupby("order_id", as_index=False)
        .agg(
            order_value=("order_value", "sum"),
            item_count=("order_item_id", "count"),
            seller_count=("seller_id", "nunique"),
        )
    )

    if "review_creation_date" in reviews.columns:
        reviews = reviews.sort_values("review_creation_date")
    review_one = reviews.drop_duplicates("order_id", keep="last")[["order_id", "review_score"]]

    output = (
        orders.merge(item_agg, on="order_id", how="left")
        .merge(review_one, on="order_id", how="left")
        .merge(customers[["customer_id", "customer_state"]], on="customer_id", how="left")
    )

    delivered_at = pd.to_datetime(output["order_delivered_customer_date"], errors="coerce")
    estimated_at = pd.to_datetime(output["order_estimated_delivery_date"], errors="coerce")
    output["is_late"] = delivered_at > estimated_at

    OUT.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(OUT, index=False)
    print(f"Wrote {len(output):,} order-level rows to {OUT}")


if __name__ == "__main__":
    main()
