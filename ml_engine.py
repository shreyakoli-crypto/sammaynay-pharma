"""
Machine Learning Engine for Sammaynay Pharma (Bpair Cotton & PRO Syringes).

Provides three scikit-learn powered capabilities:
1. Clinical Product & Needle Gauge Recommender (RandomForestClassifier)
2. B2B Lead & Inquiry Priority Scorer (TfidfVectorizer + LogisticRegression)
3. 30-Day SKU Demand Forecaster (Ridge Regression on order history)
"""

import os
import sqlite3
from typing import Dict, Any, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
ADVISOR_MODEL_PATH = os.path.join(MODEL_DIR, "product_advisor.joblib")
LEAD_MODEL_PATH = os.path.join(MODEL_DIR, "lead_scorer.joblib")


def _ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Clinical Product & Needle Gauge Recommender
# ---------------------------------------------------------------------------

SKU_METADATA: Dict[str, Dict[str, Any]] = {
    "PRO_2ML_WN_24G": {
        "product_name": "2ml Disposable Syringe",
        "variant": "With Needle (Blister Pack)",
        "needle_gauge": "24G / 30G Ultra-Fine",
        "luer_type": "Luer Slip / Luer Lock",
        "unit_price": 2.80,
        "pack_info": "100 Pcs/Inner Box • 2,000 Pcs/Outer Box",
        "rationale": "Ideal for pediatric, immunization, and low-volume intramuscular/subcutaneous dosing with minimal patient discomfort.",
    },
    "PRO_3ML_WN_22G": {
        "product_name": "3ml Disposable Syringe",
        "variant": "With Needle (Blister Pack)",
        "needle_gauge": "22G / 23G Standard",
        "luer_type": "Luer Lock / Luer Slip",
        "unit_price": 3.20,
        "pack_info": "100 Pcs/Inner Box • 2,000 Pcs/Outer Box",
        "rationale": "Best general-purpose hospital syringe for routine antibiotic, analgesic, and OPD injections.",
    },
    "PRO_5ML_WN_21G": {
        "product_name": "5ml Disposable Syringe",
        "variant": "With Needle (Blister Pack)",
        "needle_gauge": "21G / 22G Precision",
        "luer_type": "Luer Lock",
        "unit_price": 4.50,
        "pack_info": "100 Pcs/Inner Box • 2,000 Pcs/Outer Box",
        "rationale": "Designed for IV cannula flushing, drug reconstitution, and mid-volume hospital ward procedures.",
    },
    "PRO_5ML_BULK_WN": {
        "product_name": "5ml Disposable Syringe",
        "variant": "Bulk Loose (With Needle)",
        "needle_gauge": "21G / 22G",
        "luer_type": "Luer Lock / Luer Slip",
        "unit_price": 4.10,
        "pack_info": "Bulk Non-Individual • 2,000 Pcs/Outer Box (634 Boxes/40ft HC)",
        "rationale": "Maximizes unit cost efficiency for high-volume government tenders, export containers, and bulk hospital procurement.",
    },
    "PRO_10ML_SN_18G": {
        "product_name": "10ml Disposable Syringe",
        "variant": "Without Needle (Blister Pack)",
        "needle_gauge": "Compatible 18G / 21G",
        "luer_type": "Luer Lock",
        "unit_price": 5.90,
        "pack_info": "50 Pcs/Inner Box • 1,000 Pcs/Outer Box",
        "rationale": "High-volume 10ml barrel with clear graduation marks for multi-vial blood draw, irrigation, and infusion pumps.",
    },
    "BPAIR_COTTON_500G": {
        "product_name": "Bpair Absorbent Cotton Roll (Standard)",
        "variant": "500g",
        "needle_gauge": "N/A (100% Organic Cotton)",
        "luer_type": "Thin & Even Surgical Layer",
        "unit_price": 200.0,
        "pack_info": "20 Packs x 500g Master Carton",
        "rationale": "Chlorine-free, lint-free IP/BP surgical-grade cotton with <2.8s rapid absorbency for wound care and clinical hygiene.",
    },
    "BPAIR_COTTON_100G": {
        "product_name": "Bpair Absorbent Cotton Roll (Standard)",
        "variant": "100g",
        "needle_gauge": "N/A (100% Organic Cotton)",
        "luer_type": "Feather-Soft Hypoallergenic",
        "unit_price": 45.0,
        "pack_info": "Compact Retail & First-Aid Pack",
        "rationale": "Gentle, skin-friendly organic cotton tailored for baby care, beauty salons, and personal first-aid kits.",
    },
    "BPAIR_ZIGZAG_500G": {
        "product_name": "Bpair Zigzag Pleated Cotton",
        "variant": "500g Pleat",
        "needle_gauge": "N/A (Accordion Pleated)",
        "luer_type": "Hands-Free Single Pull",
        "unit_price": 220.0,
        "pack_info": "20 Packs x 500g Master Carton",
        "rationale": "Continuous zigzag pleats prevent tangling during fast-paced ER, diagnostic lab, and dermatology procedures.",
    },
}


def _train_advisor_model() -> Pipeline:
    """Train a RandomForestClassifier on representative clinical & B2B buyer scenarios."""
    rows = [
        ("vaccination", "hospital", "high", "safety", "PRO_2ML_WN_24G"),
        ("vaccination", "clinic", "medium", "safety", "PRO_2ML_WN_24G"),
        ("vaccination", "distributor", "container", "cost", "PRO_2ML_WN_24G"),
        ("pediatric", "clinic", "low", "safety", "PRO_2ML_WN_24G"),
        ("pediatric", "hospital", "medium", "safety", "PRO_2ML_WN_24G"),
        ("general_injection", "hospital", "high", "safety", "PRO_3ML_WN_22G"),
        ("general_injection", "clinic", "medium", "safety", "PRO_3ML_WN_22G"),
        ("general_injection", "pharmacy", "low", "quality", "PRO_3ML_WN_22G"),
        ("iv_flush", "hospital", "high", "safety", "PRO_5ML_WN_21G"),
        ("iv_flush", "clinic", "medium", "quality", "PRO_5ML_WN_21G"),
        ("iv_flush", "distributor", "container", "cost", "PRO_5ML_BULK_WN"),
        ("general_injection", "export", "container", "cost", "PRO_5ML_BULK_WN"),
        ("vaccination", "export", "container", "cost", "PRO_5ML_BULK_WN"),
        ("blood_draw", "hospital", "medium", "quality", "PRO_10ML_SN_18G"),
        ("blood_draw", "clinic", "low", "quality", "PRO_10ML_SN_18G"),
        ("blood_draw", "distributor", "high", "cost", "PRO_10ML_SN_18G"),
        ("wound_dressing", "hospital", "high", "quality", "BPAIR_COTTON_500G"),
        ("wound_dressing", "distributor", "container", "cost", "BPAIR_COTTON_500G"),
        ("wound_dressing", "pharmacy", "medium", "quality", "BPAIR_COTTON_500G"),
        ("baby_beauty", "pharmacy", "low", "quality", "BPAIR_COTTON_100G"),
        ("baby_beauty", "clinic", "low", "safety", "BPAIR_COTTON_100G"),
        ("baby_beauty", "distributor", "medium", "cost", "BPAIR_COTTON_100G"),
        ("lab_swab", "hospital", "high", "safety", "BPAIR_ZIGZAG_500G"),
        ("lab_swab", "clinic", "medium", "quality", "BPAIR_ZIGZAG_500G"),
        ("lab_swab", "distributor", "high", "quality", "BPAIR_ZIGZAG_500G"),
    ]
    df = pd.DataFrame(rows, columns=["use_case", "buyer_type", "volume_tier", "priority", "label"])
    X = df[["use_case", "buyer_type", "volume_tier", "priority"]]
    y = df["label"]

    preprocessor = ColumnTransformer(
        transformers=[("cat", OneHotEncoder(handle_unknown="ignore"), ["use_case", "buyer_type", "volume_tier", "priority"])]
    )
    clf = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("rf", RandomForestClassifier(n_estimators=80, random_state=42)),
        ]
    )
    clf.fit(X, y)
    _ensure_model_dir()
    joblib.dump(clf, ADVISOR_MODEL_PATH)
    return clf


def get_advisor_model() -> Pipeline:
    if os.path.exists(ADVISOR_MODEL_PATH):
        return joblib.load(ADVISOR_MODEL_PATH)
    return _train_advisor_model()


def recommend_product(use_case: str, buyer_type: str, monthly_units: int, priority: str = "quality") -> Dict[str, Any]:
    """Predict the best SKU, needle gauge, and order quantity using RandomForestClassifier."""
    if monthly_units >= 50000:
        volume_tier = "container"
    elif monthly_units >= 2000:
        volume_tier = "high"
    elif monthly_units >= 200:
        volume_tier = "medium"
    else:
        volume_tier = "low"

    model = get_advisor_model()
    sample = pd.DataFrame([{
        "use_case": use_case,
        "buyer_type": buyer_type,
        "volume_tier": volume_tier,
        "priority": priority,
    }])

    probs = model.predict_proba(sample)[0]
    classes = model.classes_
    top_idx = int(np.argmax(probs))
    predicted_key = str(classes[top_idx])
    confidence = round(float(probs[top_idx]) * 100, 1)

    meta = SKU_METADATA[predicted_key]
    suggested_qty = max(monthly_units, 2000 if "Syringe" in meta["product_name"] and volume_tier in ("high", "container") else monthly_units)

    return {
        "sku_key": predicted_key,
        "confidence_pct": confidence,
        "volume_tier": volume_tier,
        "recommended_qty": suggested_qty,
        **meta,
    }


# ---------------------------------------------------------------------------
# 2. B2B Lead & Inquiry Priority Scorer
# ---------------------------------------------------------------------------

def _train_lead_model() -> Pipeline:
    """Train a TF-IDF + LogisticRegression classifier for B2B lead priority."""
    samples = [
        ("Export 40ft High Cube container 2ml 5ml syringes CE ISO 13485 urgent quote", "High"),
        ("Hospital monthly tender 50000 sterile syringes and 500g cotton rolls", "High"),
        ("Authorized regional distributorship stockist for Maharashtra and Goa", "High"),
        ("Government medical college bulk supply order 100000 units proforma invoice", "High"),
        ("20ft container load syringes export UAE ministry supply", "High"),
        ("Diagnostic center monthly requirement 5000 syringes and zigzag cotton", "Medium"),
        ("Pharmacy chain wholesale quotation 200 units 500g absorbent cotton", "Medium"),
        ("Nursing home supply inquiry 1000 pcs 3ml syringe with 22G needle", "Medium"),
        ("Clinic sample kit request for evaluation before placing bulk order", "Medium"),
        ("OEM custom packaging quotation for 2000 pieces cotton rolls", "Medium"),
        ("Small clinic looking for 10 packs 100g cotton roll price", "Standard"),
        ("General question about shelf life and storage temperature", "Standard"),
        ("Single box inquiry for local first aid kit", "Standard"),
        ("Requesting product brochure and contact phone number", "Standard"),
        ("Retail pharmacy asking MRP of 100g cotton pack", "Standard"),
    ]
    texts = [s[0] for s in samples]
    labels = [s[1] for s in samples]

    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
        ("clf", LogisticRegression(max_iter=500, random_state=42)),
    ])
    pipe.fit(texts, labels)
    _ensure_model_dir()
    joblib.dump(pipe, LEAD_MODEL_PATH)
    return pipe


def get_lead_model() -> Pipeline:
    if os.path.exists(LEAD_MODEL_PATH):
        return joblib.load(LEAD_MODEL_PATH)
    return _train_lead_model()


def score_lead(text: str, interest_type: str = "", estimated_amount: float = 0.0, quantity: int = 0) -> Dict[str, Any]:
    """Score a B2B inquiry or order into High / Medium / Standard priority."""
    combined = f"{interest_type} {text}".strip()
    model = get_lead_model()
    probs = model.predict_proba([combined])[0]
    classes = list(model.classes_)
    prob_map = {c: float(p) for c, p in zip(classes, probs)}

    high_score = prob_map.get("High", 0.0)
    if estimated_amount >= 50000 or quantity >= 5000 or "export" in interest_type.lower():
        high_score = min(0.99, high_score + 0.35)
    elif estimated_amount >= 10000 or quantity >= 500:
        high_score = min(0.95, high_score + 0.15)

    if high_score >= 0.55:
        priority = "High"
        confidence = round(high_score * 100, 1)
        action = "Assign Senior B2B / Export Desk within 2 hrs"
    elif prob_map.get("Medium", 0.0) >= 0.38 or quantity >= 50:
        priority = "Medium"
        confidence = round(max(prob_map.get("Medium", 0.5), 0.55) * 100, 1)
        action = "Send Wholesale Slab & Free Sample Kit"
    else:
        priority = "Standard"
        confidence = round(max(prob_map.get("Standard", 0.5), 0.50) * 100, 1)
        action = "Send Standard Price List via Email"

    return {
        "priority": priority,
        "confidence_pct": confidence,
        "recommended_action": action,
    }


# ---------------------------------------------------------------------------
# 3. 30-Day SKU Demand Forecaster
# ---------------------------------------------------------------------------

def forecast_demand(db_path: str) -> List[Dict[str, Any]]:
    """
    Forecast next 30-day unit demand per product category using Ridge Regression
    over historical monthly demand combined with live orders from SQLite.
    """
    conn = sqlite3.connect(db_path)
    orders_df = pd.read_sql_query("SELECT product_name, quantity, estimated_amount FROM orders", conn)
    conn.close()

    sku_histories = {
        "Bpair Absorbent Cotton Roll (500g / 1kg)": [320, 360, 410, 455, 510, 560],
        "PRO 2ml Disposable Syringe": [42000, 48000, 55000, 61000, 68000, 74000],
        "PRO 5ml Disposable Syringe": [38000, 44000, 52000, 60000, 69000, 78000],
        "PRO 10ml Disposable Syringe": [15000, 17500, 19000, 22000, 24500, 27000],
    }

    live_cotton = int(orders_df[orders_df["product_name"].str.contains("Cotton", case=False, na=False)]["quantity"].sum())
    live_2ml = int(orders_df[orders_df["product_name"].str.contains("2ml", case=False, na=False)]["quantity"].sum())
    live_5ml = int(orders_df[orders_df["product_name"].str.contains("5ml", case=False, na=False)]["quantity"].sum())
    live_10ml = int(orders_df[orders_df["product_name"].str.contains("10ml", case=False, na=False)]["quantity"].sum())

    live_boosts = {
        "Bpair Absorbent Cotton Roll (500g / 1kg)": live_cotton,
        "PRO 2ml Disposable Syringe": live_2ml,
        "PRO 5ml Disposable Syringe": live_5ml,
        "PRO 10ml Disposable Syringe": live_10ml,
    }

    forecasts = []
    months_x = np.arange(6).reshape(-1, 1)

    for sku, hist in sku_histories.items():
        series = list(hist)
        series[-1] = max(series[-1], series[-1] + int(live_boosts[sku] * 0.1))
        y = np.array(series, dtype=float)

        reg = Ridge(alpha=1.0)
        reg.fit(months_x, y)
        next_month_pred = max(0, int(round(reg.predict(np.array([[6]]))[0])))
        growth_pct = round(((next_month_pred - series[-1]) / max(1, series[-1])) * 100, 1)

        if growth_pct >= 12.0:
            stock_status = "Scale Up Production"
        elif growth_pct >= 5.0:
            stock_status = "Optimal Stock"
        else:
            stock_status = "Stable Demand"

        forecasts.append({
            "sku": sku,
            "current_month_units": int(series[-1]),
            "predicted_next_30d_units": next_month_pred,
            "growth_pct": growth_pct,
            "stock_recommendation": stock_status,
        })

    return forecasts
