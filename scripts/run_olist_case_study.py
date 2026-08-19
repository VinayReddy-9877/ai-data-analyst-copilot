from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.forecasting import holt_winters_forecast
from src.statistics import welch_ttest

RAW = ROOT / "data" / "raw" / "olist"
ARTIFACTS = ROOT / "artifacts"
CASE_STUDY = ROOT / "case_study.md"
RESULTS_START = "<!-- AUTO_RESULTS_START -->"
RESULTS_END = "<!-- AUTO_RESULTS_END -->"


def find_csv(fragment: str) -> Path:
    matches = sorted(RAW.rglob(f"*{fragment}*.csv"))
    if not matches:
        raise FileNotFoundError(
            f"Could not find a CSV containing '{fragment}' under {RAW}. "
            "Run python scripts/download_olist.py first."
        )
    return matches[0]


def significance_statement(test: dict[str, float | int]) -> str:
    p_value = float(test["p_value"])
    ci_low = float(test["ci_low"])
    ci_high = float(test["ci_high"])
    significant = p_value < 0.05 and (ci_high < 0 or ci_low > 0)
    if significant:
        return "The comparison is statistically significant at α = 0.05 and the 95% confidence interval excludes zero."
    return "The comparison is not statistically significant at α = 0.05, so the observed gap should not be presented as conclusive evidence of a population-level difference."


def prepare_forecast_input(
    monthly: pd.Series,
    threshold: float = 0.50,
    lookback_months: int = 3,
) -> pd.Series:
    """
    Build a forecasting series from complete monthly observations.

    Trailing months are treated as incomplete when their order count is below
    `threshold` times the median of the preceding `lookback_months` months.
    The same rule is applied once to the first boundary month.

    This protects the Holt-Winters trend from collection-cutoff artifacts
    without hardcoding a specific number of months to remove.
    """
    if monthly.empty:
        raise ValueError("Monthly order series is empty.")

    forecast_input = monthly.astype(float).copy()

    # Remove anomalously sparse trailing boundary months one at a time.
    while len(forecast_input) >= lookback_months + 1:
        previous_window = forecast_input.iloc[-(lookback_months + 1):-1]
        previous_median = float(previous_window.median())
        last_month_orders = float(forecast_input.iloc[-1])

        if (
            previous_median > 0
            and last_month_orders < threshold * previous_median
        ):
            forecast_input = forecast_input.iloc[:-1]
        else:
            break

    # Remove the first boundary month if it is clearly incomplete.
    if len(forecast_input) >= lookback_months + 1:
        next_window = forecast_input.iloc[1:lookback_months + 1]
        next_median = float(next_window.median())
        first_month_orders = float(forecast_input.iloc[0])

        if next_median > 0 and first_month_orders < threshold * next_median:
            forecast_input = forecast_input.iloc[1:]

    if len(forecast_input) < 8:
        raise ValueError(
            "Not enough complete monthly observations remain for forecasting."
        )

    return forecast_input


def update_case_study(results_markdown: str) -> None:
    text = CASE_STUDY.read_text(encoding="utf-8")
    if RESULTS_START not in text or RESULTS_END not in text:
        raise RuntimeError("case_study.md is missing its generated-results markers.")

    before, remainder = text.split(RESULTS_START, 1)
    _, after = remainder.split(RESULTS_END, 1)
    updated = f"{before}{RESULTS_START}\n{results_markdown.strip()}\n{RESULTS_END}{after}"
    CASE_STUDY.write_text(updated, encoding="utf-8")


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)

    orders = pd.read_csv(
        find_csv("orders_dataset"),
        parse_dates=[
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    )
    reviews = pd.read_csv(find_csv("order_reviews_dataset"))
    items = pd.read_csv(find_csv("order_items_dataset"))
    products = pd.read_csv(find_csv("products_dataset"))
    customers = pd.read_csv(find_csv("customers_dataset"))
    translation = pd.read_csv(find_csv("product_category_name_translation"))

    # Delivery performance -------------------------------------------------
    delivered = orders.loc[
        orders["order_status"].eq("delivered")
        & orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    ].copy()
    delivered["is_late"] = (
        delivered["order_delivered_customer_date"]
        > delivered["order_estimated_delivery_date"]
    )
    late_orders = int(delivered["is_late"].sum())
    late_delivery_rate = float(delivered["is_late"].mean())

    # Review-score comparison ---------------------------------------------
    if "review_creation_date" in reviews.columns:
        reviews = reviews.sort_values("review_creation_date")
    review_one = reviews.drop_duplicates("order_id", keep="last")[["order_id", "review_score"]]
    review_delivery = (
        delivered[["order_id", "is_late"]]
        .merge(review_one, on="order_id", how="inner")
        .dropna(subset=["review_score"])
    )
    late_scores = review_delivery.loc[review_delivery["is_late"], "review_score"]
    on_time_scores = review_delivery.loc[~review_delivery["is_late"], "review_score"]
    review_test = welch_ttest(late_scores, on_time_scores)
    review_score_drop = float(on_time_scores.mean() - late_scores.mean())

    # Category value -------------------------------------------------------
    category_value = (
        items.assign(item_plus_freight=items["price"] + items["freight_value"])
        .merge(products[["product_id", "product_category_name"]], on="product_id", how="left")
        .merge(translation, on="product_category_name", how="left")
        .assign(
            product_category_name_english=lambda frame: frame["product_category_name_english"].fillna("unknown")
        )
        .groupby("product_category_name_english", as_index=False)["item_plus_freight"]
        .sum()
        .sort_values("item_plus_freight", ascending=False)
    )
    category_value.to_csv(ARTIFACTS / "olist_category_value.csv", index=False)
    top_category = str(category_value.iloc[0]["product_category_name_english"])
    top_category_value = float(category_value.iloc[0]["item_plus_freight"])

    # State delivery diagnostic -------------------------------------------
    state_delivery = (
        delivered.merge(customers[["customer_id", "customer_state"]], on="customer_id", how="left")
        .groupby("customer_state", as_index=False)
        .agg(
            delivered_orders=("order_id", "nunique"),
            late_orders=("is_late", "sum"),
            late_delivery_rate=("is_late", "mean"),
        )
        .sort_values(["late_delivery_rate", "delivered_orders"], ascending=[False, False])
    )
    state_delivery.to_csv(ARTIFACTS / "olist_state_delivery.csv", index=False)
    eligible_states = state_delivery[state_delivery["delivered_orders"] >= 500]
    top_state = eligible_states.iloc[0] if not eligible_states.empty else None

    # Seller delivery diagnostic ------------------------------------------
    seller_orders = items[["order_id", "seller_id"]].drop_duplicates()
    seller_delivery = (
        seller_orders.merge(delivered[["order_id", "is_late"]], on="order_id", how="inner")
        .groupby("seller_id", as_index=False)
        .agg(
            delivered_orders=("order_id", "nunique"),
            late_orders=("is_late", "sum"),
            late_delivery_rate=("is_late", "mean"),
        )
        .sort_values(["late_delivery_rate", "delivered_orders"], ascending=[False, False])
    )
    seller_delivery.to_csv(ARTIFACTS / "olist_seller_delivery.csv", index=False)
    eligible_sellers = seller_delivery[seller_delivery["delivered_orders"] >= 100]
    top_seller = eligible_sellers.iloc[0] if not eligible_sellers.empty else None

    # Monthly seasonality + transparent baseline forecast ------------------
    monthly = (
        orders.dropna(subset=["order_purchase_timestamp"])
        .assign(month=lambda frame: frame["order_purchase_timestamp"].dt.to_period("M"))
        .groupby("month")["order_id"]
        .nunique()
        .sort_index()
    )
    peak_month = monthly.idxmax()
    peak_month_orders = int(monthly.max())

    # Validate boundary months before forecasting so incomplete collection
    # periods do not distort the Holt-Winters trend.
    forecast_input = prepare_forecast_input(monthly)
    seasonal_periods = 12 if len(forecast_input) >= 24 else None
    forecast = holt_winters_forecast(
        forecast_input,
        periods=6,
        seasonal_periods=seasonal_periods,
    )
    future_months = pd.period_range(forecast_input.index[-1] + 1, periods=6, freq="M")
    forecast.index = [str(month) for month in future_months]
    forecast.index.name = "month"
    forecast.to_csv(ARTIFACTS / "olist_order_forecast.csv")

    findings = {
        "orders_rows": int(len(orders)),
        "delivered_orders": int(len(delivered)),
        "late_orders": late_orders,
        "late_delivery_rate": late_delivery_rate,
        "late_review_mean": float(late_scores.mean()),
        "on_time_review_mean": float(on_time_scores.mean()),
        "review_score_drop_late_vs_on_time": review_score_drop,
        "review_score_welch_test": review_test,
        "top_category": top_category,
        "top_category_item_plus_freight_value": top_category_value,
        "peak_order_month": str(peak_month),
        "peak_month_orders": peak_month_orders,
        "state_threshold_delivered_orders": 500,
        "highest_late_rate_state": None if top_state is None else str(top_state["customer_state"]),
        "highest_late_rate_state_value": None if top_state is None else float(top_state["late_delivery_rate"]),
        "highest_late_rate_state_delivered_orders": None if top_state is None else int(top_state["delivered_orders"]),
        "seller_threshold_delivered_orders": 100,
        "highest_late_rate_seller": None if top_seller is None else str(top_seller["seller_id"]),
        "highest_late_rate_seller_value": None if top_seller is None else float(top_seller["late_delivery_rate"]),
        "highest_late_rate_seller_delivered_orders": None if top_seller is None else int(top_seller["delivered_orders"]),
        "forecast_method": "Holt-Winters additive trend" + (" + additive seasonality" if seasonal_periods else ""),
        "forecast_periods": 6,
        "forecast_training_start": str(forecast_input.index[0]),
        "forecast_training_end": str(forecast_input.index[-1]),
        "forecast_training_observations": int(len(forecast_input)),
        "first_forecast_month": str(future_months[0]),
        "first_forecast_value": float(forecast.iloc[0]["forecast"]),
    }
    (ARTIFACTS / "olist_findings.json").write_text(
        json.dumps(findings, indent=2), encoding="utf-8"
    )

    p_value = float(review_test["p_value"])
    ci_low = float(review_test["ci_low"])
    ci_high = float(review_test["ci_high"])
    sig_text = significance_statement(review_test)
    p_display = "< 0.001" if p_value < 0.001 else f"= {p_value:.4f}"

    state_evidence = (
        f"Among states with at least 500 delivered orders, **{top_state['customer_state']}** had the highest "
        f"late-delivery rate at **{float(top_state['late_delivery_rate']):.2%}** across "
        f"**{int(top_state['delivered_orders']):,}** delivered orders."
        if top_state is not None
        else "No state met the 500-delivered-order threshold."
    )
    seller_evidence = (
        f"Among sellers associated with at least 100 delivered orders, seller **{top_seller['seller_id']}** had the "
        f"highest late-delivery rate at **{float(top_seller['late_delivery_rate']):.2%}** across "
        f"**{int(top_seller['delivered_orders']):,}** delivered seller-orders."
        if top_seller is not None
        else "No seller met the 100-delivered-order threshold."
    )

    results_markdown = f"""
### 1. Delivery Performance
**Observation:** **{late_delivery_rate:.2%}** of delivered orders arrived after the estimated delivery date.

**Evidence:** **{late_orders:,}** of **{len(delivered):,}** delivered orders were classified as late using `order_delivered_customer_date > order_estimated_delivery_date`.

**Recommendation:** Prioritize route, customer-state and seller-level diagnostics before changing delivery promises globally.

### 2. Review Score Impact
**Observation:** Late deliveries averaged **{late_scores.mean():.2f}** stars versus **{on_time_scores.mean():.2f}** for on-time deliveries, a **{review_score_drop:.2f}-point lower** average review score for late orders.

**Evidence:** Welch's t-test produced **t = {review_test['t_stat']:.2f}**, **p {p_display}**, with a late-minus-on-time mean difference of **{review_test['mean_diff']:.3f}** and **95% CI [{ci_low:.3f}, {ci_high:.3f}]**. Cohen's d = **{review_test['cohens_d']:.3f}**. {sig_text}

**Recommendation:** Treat this result as an association. Test operational interventions such as more conservative delivery-date promises or proactive delay notifications and measure both expectation accuracy and review score.

### 3. Category Value Concentration
**Observation:** **{top_category}** had the highest combined item-price-plus-freight value.

**Evidence:** The category contributed **{top_category_value:,.2f}** in dataset currency units based on `SUM(price + freight_value)`.

**Recommendation:** Compare delivery reliability, seller concentration and repeat demand within the highest-value categories before prioritizing inventory or logistics actions.

### 4. Order Seasonality
**Observation:** Order volume peaked in **{peak_month}**.

**Evidence:** The peak month contained **{peak_month_orders:,}** distinct orders. Before fitting Holt-Winters, boundary months with order volume below 50% of the median of the preceding three months were excluded from the training series. The final training window runs from **{forecast_input.index[0]}** through **{forecast_input.index[-1]}** across **{len(forecast_input)}** monthly observations. The six-period baseline forecast is written to `artifacts/olist_order_forecast.csv`; the first forecasted month is **{future_months[0]}** at approximately **{forecast.iloc[0]['forecast']:,.0f}** orders.

**Recommendation:** Use historical peaks as a capacity-planning signal, while treating the Holt-Winters output as a transparent baseline rather than a production demand forecast.

### 5. Delivery Hotspots
**Observation:** Minimum-volume thresholds identify where late-delivery investigation can start without ranking very small samples at the top.

**Evidence:** {state_evidence} {seller_evidence}

**Recommendation:** Review carrier/SLA performance and seller fulfillment behavior in the highest-volume problem segments first, then compare whether the same patterns persist by product category and route.

## Overall Recommendation
Late delivery is associated with materially lower review scores in this dataset. The strongest next step is to isolate the operational drivers behind late orders by state, seller and route, then A/B test a delivery-expectation intervention rather than assuming the observational relationship is causal.
"""

    update_case_study(results_markdown)
    (ARTIFACTS / "olist_case_study_results.md").write_text(
        results_markdown.strip() + "\n", encoding="utf-8"
    )

    resume_evidence = f"""# Resume Evidence — Computed from Olist

Use these numbers only after this script has run successfully on the downloaded dataset.

**Advanced AI Data Analyst Copilot** | Python, Gemini API, DuckDB, SQLGlot, Streamlit, Plotly, SciPy, Statsmodels

- Built an auditable analytics copilot for CSV, Excel and Parquet with multi-sheet ingestion, messy-header detection, lexical schema retrieval, semantic metrics and SQLGlot AST-based read-only execution controls.
- Analyzed **{len(orders):,} orders** and found **{late_delivery_rate:.2%}** of **{len(delivered):,} delivered orders** arrived late; late deliveries averaged **{review_score_drop:.2f} review points lower** than on-time deliveries (Welch's t = {review_test['t_stat']:.2f}, p {p_display}).
- Identified **{top_category}** as the highest category by item-price-plus-freight value at **{top_category_value:,.2f} dataset currency units**, and built a six-period Holt-Winters baseline forecast for monthly order demand.
"""
    (ARTIFACTS / "resume_evidence.md").write_text(resume_evidence, encoding="utf-8")

    print(json.dumps(findings, indent=2))
    print(f"\nUpdated {CASE_STUDY}")
    print(f"Wrote analysis artifacts to {ARTIFACTS}")


if __name__ == "__main__":
    main()

    