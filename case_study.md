# Olist E-commerce Analytics Case Study

## Business Problem
Marketplace teams need a repeatable way to investigate delivery reliability, customer satisfaction, category value and demand seasonality without rebuilding the same analysis manually across spreadsheets and SQL queries.

## Dataset
The workflow uses the public Brazilian E-Commerce dataset by Olist. Source tables are downloaded into `data/raw/olist/` and remain separate from the processed Streamlit demo table.

The analysis uses the orders, order items, reviews, products, customers and product-category translation tables. No synthetic rows are introduced into the case-study calculations.

## Analytical Questions
1. What share of delivered orders arrived after the estimated delivery date?
2. How different were review scores for late versus on-time deliveries?
3. Which product category generated the highest item-price-plus-freight value?
4. When did monthly order volume peak?
5. Which customer states and sellers show the highest late-delivery rates after applying minimum-volume thresholds?
6. What does a transparent Holt-Winters baseline forecast show for the next six months?

## Approach and Methodology
- Delivery status is derived from `order_delivered_customer_date > order_estimated_delivery_date` for delivered orders with both timestamps available.
- Reviews are reduced to one review per order before the late-versus-on-time comparison to avoid double counting.
- Welch's t-test compares review scores without assuming equal group variances or equal sample sizes.
- Category value is defined as `price + freight_value`; it is reported as item-plus-freight value rather than being presented as audited company revenue.
- State rankings require at least 500 delivered orders; seller rankings require at least 100 delivered seller-orders to reduce small-sample noise.
- Monthly forecasting uses Holt-Winters as an explainable baseline. The displayed interval is an approximate residual band rather than a guaranteed probabilistic coverage interval.

## Reproduce the Analysis
```bash
python scripts/download_olist.py
python scripts/prepare_olist_demo.py
python scripts/run_olist_case_study.py
```

The workflow writes:
- `artifacts/olist_findings.json`
- `artifacts/olist_order_forecast.csv`
- `artifacts/olist_state_delivery.csv`
- `artifacts/olist_seller_delivery.csv`
- `artifacts/olist_category_value.csv`

`run_olist_case_study.py` also writes the computed findings into the Results section below, so the case study and resume evidence come from the data actually analyzed.

## Results
<!-- AUTO_RESULTS_START -->
### 1. Delivery Performance
**Observation:** **8.11%** of delivered orders arrived after the estimated delivery date.

**Evidence:** **7,826** of **96,470** delivered orders were classified as late using `order_delivered_customer_date > order_estimated_delivery_date`.

**Recommendation:** Prioritize route, customer-state and seller-level diagnostics before changing delivery promises globally.

### 2. Review Score Impact
**Observation:** Late deliveries averaged **2.57** stars versus **4.29** for on-time deliveries, a **1.73-point lower** average review score for late orders.

**Evidence:** Welch's t-test produced **t = -89.38**, **p < 0.001**, with a late-minus-on-time mean difference of **-1.729** and **95% CI [-1.767, -1.691]**. Cohen's d = **-1.445**. The comparison is statistically significant at α = 0.05 and the 95% confidence interval excludes zero.

**Recommendation:** Treat this result as an association. Test operational interventions such as more conservative delivery-date promises or proactive delay notifications and measure both expectation accuracy and review score.

### 3. Category Value Concentration
**Observation:** **health_beauty** had the highest combined item-price-plus-freight value.

**Evidence:** The category contributed **1,441,248.07** in dataset currency units based on `SUM(price + freight_value)`.

**Recommendation:** Compare delivery reliability, seller concentration and repeat demand within the highest-value categories before prioritizing inventory or logistics actions.

### 4. Order Seasonality
**Observation:** Order volume peaked in **2017-11**.

**Evidence:** The peak month contained **7,544** distinct orders. Before fitting Holt-Winters, boundary months with order volume below 50% of the median of the preceding three months were excluded from the training series. The final training window runs from **2016-10** through **2018-08** across **22** monthly observations. The six-period baseline forecast is written to `artifacts/olist_order_forecast.csv`; the first forecasted month is **2018-09** at approximately **6,087** orders.

**Recommendation:** Use historical peaks as a capacity-planning signal, while treating the Holt-Winters output as a transparent baseline rather than a production demand forecast.

### 5. Delivery Hotspots
**Observation:** Minimum-volume thresholds identify where late-delivery investigation can start without ranking very small samples at the top.

**Evidence:** Among states with at least 500 delivered orders, **MA** had the highest late-delivery rate at **19.67%** across **717** delivered orders. Among sellers associated with at least 100 delivered orders, seller **06a2c3af7b3aee5d69171b0e14f0ee87** had the highest late-delivery rate at **23.14%** across **389** delivered seller-orders.

**Recommendation:** Review carrier/SLA performance and seller fulfillment behavior in the highest-volume problem segments first, then compare whether the same patterns persist by product category and route.

## Overall Recommendation
Late delivery is associated with materially lower review scores in this dataset. The strongest next step is to isolate the operational drivers behind late orders by state, seller and route, then A/B test a delivery-expectation intervention rather than assuming the observational relationship is causal.
<!-- AUTO_RESULTS_END -->

## Interpretation Standard
Statistical association is kept separate from causal claims. Recommendations are framed as actions to investigate or test rather than conclusions the observational dataset cannot prove.
