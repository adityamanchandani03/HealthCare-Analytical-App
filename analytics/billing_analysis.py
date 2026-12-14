"""
Billing and revenue analytics module.

Aggregates directly from the `billing` fact table with safe numeric conversions
to prevent duplicate counting from many-to-many joins.
"""

from typing import Any, Dict
import pandas as pd


def _safe_sum(df: pd.DataFrame, col: str) -> float:
    """Safely sum a numeric/currency column, returning 0.0 if missing."""
    if col not in df.columns or df.empty:
        return 0.0
    vals = pd.to_numeric(df[col], errors="coerce").dropna()
    return round(float(vals.sum()), 2)


def analyze_billing(billing_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute billing KPIs, payment status breakdown, and monthly revenue trends."""
    if billing_df is None or billing_df.empty:
        return {
            "kpis": {
                "total_bills": 0,
                "total_billed": 0.0,
                "total_insurance_covered": 0.0,
                "total_patient_paid": 0.0,
                "total_outstanding": 0.0,
                "collection_rate_pct": 0.0,
            },
            "payment_status_distribution": pd.DataFrame(
                columns=["Payment Status", "Bill Count", "Total Billed ($)"]
            ),
            "revenue_trends": pd.DataFrame(
                columns=["Period", "Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"]
            ),
            "billed_amount_series": pd.Series(dtype="float64"),
        }

    total_bills = int(len(billing_df))
    total_billed = _safe_sum(billing_df, "Amount Billed ($)")
    total_insurance = _safe_sum(billing_df, "Insurance Covered ($)")
    total_patient_paid = _safe_sum(billing_df, "Patient Paid ($)")
    total_outstanding = _safe_sum(billing_df, "Outstanding ($)")

    collected = total_insurance + total_patient_paid
    collection_rate = round((collected / total_billed) * 100.0, 1) if total_billed > 0 else 0.0

    billed_series = (
        pd.to_numeric(billing_df["Amount Billed ($)"], errors="coerce").dropna()
        if "Amount Billed ($)" in billing_df.columns
        else pd.Series(dtype="float64")
    )

    payment_status_dist = pd.DataFrame(
        columns=["Payment Status", "Bill Count", "Total Billed ($)"]
    )
    if "Payment Status" in billing_df.columns:
        temp = billing_df[["Payment Status"]].copy()
        temp["Billed"] = (
            pd.to_numeric(billing_df["Amount Billed ($)"], errors="coerce").fillna(0.0)
            if "Amount Billed ($)" in billing_df.columns
            else 0.0
        )
        temp = temp.dropna(subset=["Payment Status"])
        if not temp.empty:
            payment_status_dist = (
                temp.groupby("Payment Status")["Billed"]
                .agg(["count", "sum"])
                .reset_index()
                .rename(columns={"count": "Bill Count", "sum": "Total Billed ($)"})
                .sort_values("Bill Count", ascending=False)
            )
            payment_status_dist["Total Billed ($)"] = payment_status_dist["Total Billed ($)"].round(2)

    revenue_trends = pd.DataFrame(
        columns=["Period", "Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"]
    )
    if "Bill Date" in billing_df.columns:
        temp_rev = billing_df.copy()
        temp_rev["Bill Date"] = pd.to_datetime(temp_rev["Bill Date"], errors="coerce")
        temp_rev = temp_rev.dropna(subset=["Bill Date"])
        if not temp_rev.empty:
            temp_rev["Period"] = temp_rev["Bill Date"].dt.to_period("M").astype(str)
            for col in ["Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"]:
                temp_rev[col] = (
                    pd.to_numeric(temp_rev[col], errors="coerce").fillna(0.0)
                    if col in temp_rev.columns
                    else 0.0
                )
            revenue_trends = (
                temp_rev.groupby("Period")[
                    ["Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"]
                ]
                .sum()
                .reset_index()
                .sort_values("Period")
            )
            for col in ["Amount Billed ($)", "Patient Paid ($)", "Insurance Covered ($)"]:
                revenue_trends[col] = revenue_trends[col].round(2)

    return {
        "kpis": {
            "total_bills": total_bills,
            "total_billed": total_billed,
            "total_insurance_covered": total_insurance,
            "total_patient_paid": total_patient_paid,
            "total_outstanding": total_outstanding,
            "collection_rate_pct": collection_rate,
        },
        "payment_status_distribution": payment_status_dist,
        "revenue_trends": revenue_trends,
        "billed_amount_series": billed_series,
    }
