
"""Beginner SMIF project: compare NVIDIA and Intel using SEC annual facts.

In PyCharm, install packages first:
    pip install requests pandas matplotlib

Replace the email below with your own before running.
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt

# 1. Settings
EMAIL = "tc3201a@american.edu"  # Change this to your email
COMPANIES = {"NVDA": "0001045810", "INTC": "0000050863"}

# Four financial metrics and their experimental screening thresholds
THRESHOLDS = {
    "Revenue Growth": 0.00,
    "Operating Margin": 0.10,
    "Net Profit Margin": 0.05,
    "ROA": 0.05,
}

# Common SEC XBRL tags (companies may use different tags)
TAGS = {
    "Revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "Operating Income": ["OperatingIncomeLoss"],
    "Net Income": ["NetIncomeLoss"],
    "Assets": ["Assets"],
}


def annual_values(facts, tag_names):
    """Return a dictionary: fiscal year -> value from annual 10-K facts."""
    for tag in tag_names:
        if tag not in facts:
            continue
        records = facts[tag].get("units", {}).get("USD", [])
        result = {}
        # Select original annual filing facts, avoiding comparative duplicates.
        for item in records:
            if item.get("form") != "10-K" or item.get("fp") != "FY":
                continue
            if item.get("frame") is None or not item["frame"].startswith("CY"):
                continue
            # Income-statement values should cover approximately one year.
            if "start" in item:
                days = (pd.to_datetime(item["end"]) - pd.to_datetime(item["start"])).days
                if days < 330 or days > 380:
                    continue
            year = item.get("fy")
            if year is not None:
                result[year] = item["val"]
        if result:
            return result
    return {}


all_rows = []
headers = {"User-Agent": "SMIF Student Research " + EMAIL}

# 2. Download data and calculate metrics
for ticker, cik in COMPANIES.items():
    print("Downloading", ticker)
    url = "https://data.sec.gov/api/xbrl/companyfacts/CIK" + cik + ".json"
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    facts = response.json()["facts"].get("us-gaap", {})

    values = {}
    for name, tags in TAGS.items():
        values[name] = annual_values(facts, tags)

    # Find fiscal years where all four financial fields are present.
    years = sorted(set.intersection(*(set(v) for v in values.values())))
    if len(years) < 2:
        print("Not enough comparable annual data for", ticker)
        continue

    year = years[-1]
    previous_year = year - 1
    if previous_year not in years:
        print("No prior year for", ticker)
        continue

    revenue = values["Revenue"][year]
    old_revenue = values["Revenue"][previous_year]
    operating_income = values["Operating Income"][year]
    net_income = values["Net Income"][year]
    assets = values["Assets"][year]
    old_assets = values["Assets"][previous_year]

    if revenue == 0 or old_revenue == 0 or assets + old_assets == 0:
        print("Cannot calculate ratios for", ticker)
        continue

    row = {
        "Ticker": ticker,
        "Fiscal Year": year,
        "Revenue Growth": revenue / old_revenue - 1,
        "Operating Margin": operating_income / revenue,
        "Net Profit Margin": net_income / revenue,
        "ROA": net_income / ((assets + old_assets) / 2),
    }
    row["Score"] = sum(row[name] > threshold for name, threshold in THRESHOLDS.items())
    all_rows.append(row)

# 3. Print and save the results
if not all_rows:
    raise ValueError("No results. Check your email, connection, and SEC tags.")

df = pd.DataFrame(all_rows)
print("\nFinancial screening results:")
print(df.to_string(index=False))
df.to_csv("smif_results.csv", index=False)

# 4. Create four simple charts
fig, axes = plt.subplots(2, 2, figsize=(10, 7))
for ax, (metric, threshold) in zip(axes.flat, THRESHOLDS.items()):
    ax.bar(df["Ticker"], df[metric] * 100)
    ax.axhline(threshold * 100, color="red", linestyle="--", label="Threshold")
    ax.set_title(metric)
    ax.set_ylabel("Percent (%)")
    ax.legend()

plt.tight_layout()
plt.savefig("smif_charts.png", dpi=150)
plt.show()
print("Saved: smif_results.csv and smif_charts.png")

# Note: This is a learning MVP. SEC frames/tags and fiscal years may differ.
# Verify values against the original 10-K before using them in a report.
