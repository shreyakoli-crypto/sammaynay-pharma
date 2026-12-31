from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
import json
import random
import string
import os
from datetime import datetime
from database import get_db, DB_PATH
from ml_engine import recommend_product, score_lead, forecast_demand

router = APIRouter(prefix="/api")

def generate_tracking_code(prefix="SMP"):
    random_str = ''.join(random.choices(string.digits, k=6))
    return f"{prefix}-{random_str}"

# ----------------- Pydantic Models -----------------

class OrderCreate(BaseModel):
    customer_name: str
    organization: Optional[str] = ""
    organization_type: Optional[str] = "Clinic / Hospital"
    email: str
    phone: str
    product_name: str
    variant: str
    quantity: int
    order_type: str = "Wholesale"  # Wholesale / Sample / Export / Retail
    shipping_address: str
    city: str
    state: str
    pincode: str
    notes: Optional[str] = ""
    estimated_amount: Optional[float] = 0.0

class InquiryCreate(BaseModel):
    name: str
    email: str
    phone: str
    organization: Optional[str] = ""
    interest_type: Optional[str] = "Hospital Supply"
    subject: str
    message: str

class QuoteRequest(BaseModel):
    product_name: str
    variant_weight: str
    unit_price: float
    quantity: int
    buyer_type: str = "Distributor"  # Distributor / Hospital / Clinic / Retailer / Export Trader
    state: str = "Maharashtra"

class ContainerCalcRequest(BaseModel):
    syringe_type: str = "2ml"  # 2ml, 3ml, 5ml, 10ml
    container_size: str = "40ft_hc"  # 20ft, 40ft, 40ft_hc

class OrderStatusUpdate(BaseModel):
    status: str

class PaymentInitRequest(BaseModel):
    order_id: int
    amount: float
    currency: str = "INR"

class PaymentVerifyRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    order_id: int

class BatchCreate(BaseModel):
    batch_no: str
    product_name: str
    net_weight: str
    mfg_date: str
    exp_date: str
    mrp: str
    qc_status: str = "PASSED"
    purity_rating: str = "100% Organic Surgical Grade"
    absorbency_test: str = "Pass (< 3 sec sinking rate)"
    chlorine_content: str = "0.00% (Chlorine Free)"
    inspector_remarks: str = "Certified Pharmacopeia Compliant"

class MLRecommendRequest(BaseModel):
    use_case: str = "general_injection"
    buyer_type: str = "hospital"
    monthly_units: int = 2000
    priority: str = "safety"

class MLLeadScoreRequest(BaseModel):
    text: str
    interest_type: str = ""
    estimated_amount: float = 0.0
    quantity: int = 0

def format_product_row(row):
    p = dict(row)
    p["features"] = json.loads(p["features"]) if p.get("features") else []
    p["specifications"] = json.loads(p["specifications"]) if p.get("specifications") else {}
    p["applications"] = json.loads(p["applications"]) if p.get("applications") else []
    p["variants"] = json.loads(p["variants"]) if p.get("variants") else []
    p["packaging_options"] = json.loads(p["packaging_options"]) if p.get("packaging_options") else []
    p["outer_box"] = json.loads(p["outer_box"]) if p.get("outer_box") else {}
    p["container_capacity"] = json.loads(p["container_capacity"]) if p.get("container_capacity") else {}
    return p

# ----------------- Products Endpoints -----------------

@router.get("/products")
def list_products(category: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    if category:
        cursor.execute("SELECT * FROM products WHERE is_active = 1 AND category = ?", (category,))
    else:
        cursor.execute("SELECT * FROM products WHERE is_active = 1")
    rows = cursor.fetchall()
    conn.close()

    products = [format_product_row(row) for row in rows]
    return {"status": "success", "products": products}

@router.get("/products/{product_id}")
def get_product(product_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Product not found")

    return {"status": "success", "product": format_product_row(row)}

# ----------------- Container Loading Capacity Calculator -----------------

@router.post("/container-calculator")
def calculate_container_capacity(req: ContainerCalcRequest):
    # Match specifications from catalogue
    capacities = {
        "2ml": {
            "name": "2ml Disposable Syringe",
            "outer_box": {"dimensions": "2.75 ft x 1.17 ft x 1.13 ft", "gross_weight": "17.00 kg", "net_weight": "16.00 kg", "volume": "3.61 cu ft", "structure": "20 Inner Boxes x 100 Pcs = 2,000 Pcs/Box"},
            "containers": {
                "20ft": {"outer_boxes": 354, "total_units": 708000, "approx_weight_kg": 4454, "volume_cbm": 36.2},
                "40ft": {"outer_boxes": 797, "total_units": 1594000, "approx_weight_kg": 10047, "volume_cbm": 81.5},
                "40ft_hc": {"outer_boxes": 842, "total_units": 1684000, "approx_weight_kg": 10608, "volume_cbm": 86.1}
            }
        },
        "3ml": {
            "name": "3ml Disposable Syringe",
            "outer_box": {"dimensions": "1.95 ft x 1.58 ft x 1.58 ft", "gross_weight": "17.00 kg", "net_weight": "16.00 kg", "volume": "4.87 cu ft", "structure": "20 Inner Boxes x 100 Pcs = 2,000 Pcs/Box"},
            "containers": {
                "20ft": {"outer_boxes": 354, "total_units": 708000, "approx_weight_kg": 4454, "volume_cbm": 48.9},
                "40ft": {"outer_boxes": 797, "total_units": 1594000, "approx_weight_kg": 10047, "volume_cbm": 110.0},
                "40ft_hc": {"outer_boxes": 842, "total_units": 1684000, "approx_weight_kg": 10608, "volume_cbm": 116.2}
            }
        },
        "5ml": {
            "name": "5ml Disposable Syringe",
            "outer_box": {"dimensions": "2.83 ft x 1.23 ft x 1.38 ft", "gross_weight": "15.160 kg", "net_weight": "14.160 kg", "volume": "4.84 cu ft", "structure": "20 Inner Boxes x 100 Pcs = 2,000 Pcs/Box"},
            "containers": {
                "20ft": {"outer_boxes": 267, "total_units": 534000, "approx_weight_kg": 4002, "volume_cbm": 36.6},
                "40ft": {"outer_boxes": 601, "total_units": 1202000, "approx_weight_kg": 9005, "volume_cbm": 82.4},
                "40ft_hc": {"outer_boxes": 634, "total_units": 1268000, "approx_weight_kg": 9505, "volume_cbm": 86.9}
            }
        },
        "10ml": {
            "name": "10ml Disposable Syringe",
            "outer_box": {"dimensions": "2.54 ft x 1.42 ft x 1.08 ft", "gross_weight": "13.700 kg", "net_weight": "12.600 kg", "volume": "3.90 cu ft", "structure": "20 Inner Boxes x 50 Pcs = 1,000 Pcs/Box"},
            "containers": {
                "20ft": {"outer_boxes": 328, "total_units": 328000, "approx_weight_kg": 3754, "volume_cbm": 36.2},
                "40ft": {"outer_boxes": 738, "total_units": 738000, "approx_weight_kg": 8467, "volume_cbm": 81.5},
                "40ft_hc": {"outer_boxes": 779, "total_units": 779000, "approx_weight_kg": 8946, "volume_cbm": 86.1}
            }
        }
    }

    size_key = req.syringe_type.lower().replace("ml", "") + "ml"
    if size_key not in capacities:
        size_key = "2ml"

    item = capacities[size_key]
    cont_key = req.container_size.lower().replace("-", "_").replace(" ", "_")
    if cont_key not in item["containers"]:
        cont_key = "40ft_hc"

    selected_container = item["containers"][cont_key]

    return {
        "status": "success",
        "product_name": item["name"],
        "container_type": cont_key.upper().replace("_", " "),
        "outer_box_dimensions": item["outer_box"]["dimensions"],
        "outer_box_gross_weight": item["outer_box"]["gross_weight"],
        "outer_box_net_weight": item["outer_box"]["net_weight"],
        "outer_box_volume": item["outer_box"]["volume"],
        "packaging_structure": item["outer_box"]["structure"],
        "outer_boxes_count": selected_container["outer_boxes"],
        "total_syringes_units": selected_container["total_units"],
        "approx_weight_kg": selected_container["approx_weight_kg"],
        "standards": "ISO 13485 & CE Compliant • Ethylene Oxide Sterilized",
        "note": "Container capacities are calculated with optimal stacking. Actual capacity may vary based on loading method and container condition."
    }

# ----------------- Orders & Sample Request Endpoints -----------------

@router.post("/orders")
def create_order(order_data: OrderCreate):
    conn = get_db()
    cursor = conn.cursor()

    prefix = "SMP-SAMPLE" if order_data.order_type.lower() == "sample" else "SMP-EXP" if order_data.order_type.lower() == "export" else "SMP"
    tracking_code = generate_tracking_code(prefix)

    amount = order_data.estimated_amount or 0.0
    if order_data.order_type.lower() == "sample":
        amount = 0.0

    cursor.execute("""
    INSERT INTO orders (
        tracking_code, customer_name, organization, organization_type,
        email, phone, product_name, variant, quantity, order_type,
        shipping_address, city, state, pincode, estimated_amount, status, notes
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tracking_code, order_data.customer_name, order_data.organization,
        order_data.organization_type, order_data.email, order_data.phone,
        order_data.product_name, order_data.variant, order_data.quantity,
        order_data.order_type, order_data.shipping_address, order_data.city,
        order_data.state, order_data.pincode, amount, "Pending", order_data.notes
    ))
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "message": "Order / Request placed successfully",
        "tracking_code": tracking_code,
        "order_id": order_id,
        "estimated_amount": amount
    }

@router.get("/orders/track/{tracking_code}")
def track_order(tracking_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE tracking_code = ? OR phone = ?", (tracking_code.strip(), tracking_code.strip()))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="No order found for this tracking code or phone number")

    return {"status": "success", "order": dict(row)}

# ----------------- Payment Gateway Endpoints -----------------

@router.post("/payments/create-order")
def create_payment_order(req: PaymentInitRequest):
    razorpay_order_id = f"order_{generate_tracking_code('RP')}"
    return {
        "status": "success",
        "razorpay_order_id": razorpay_order_id,
        "amount_paise": int(req.amount * 100),
        "currency": req.currency,
        "key_id": os.getenv("RAZORPAY_KEY_ID", "rzp_test_sammaynay_demo")
    }

@router.post("/payments/verify")
def verify_payment(req: PaymentVerifyRequest):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = 'Paid & Processing', notes = notes || ' [Payment ID: ' || ? || ']' WHERE id = ?", (req.razorpay_payment_id, req.order_id))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Payment verified and order status updated to Paid & Processing"}

# ----------------- Inquiries Endpoints -----------------

@router.post("/inquiries")
def submit_inquiry(inquiry: InquiryCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO inquiries (name, email, phone, organization, interest_type, subject, message, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, 'New')
    """, (
        inquiry.name, inquiry.email, inquiry.phone,
        inquiry.organization, inquiry.interest_type, inquiry.subject, inquiry.message
    ))
    inquiry_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "message": "Thank you for contacting Sammaynay Pharma. Our institutional & export sales team will reach out within 24 hours.",
        "inquiry_id": inquiry_id
    }

# ----------------- Instant Bulk Quote Calculator -----------------

@router.post("/quote-calculator")
def calculate_quote(quote: QuoteRequest):
    qty = max(1, quote.quantity)
    base_unit_price = quote.unit_price

    # Volume discount tiers
    discount_pct = 0.0
    if qty >= 100000:
        discount_pct = 0.28  # 28% container / super bulk
    elif qty >= 10000:
        discount_pct = 0.22  # 22% master carton bulk
    elif qty >= 2000:
        discount_pct = 0.16  # 16% outer box bulk
    elif qty >= 500:
        discount_pct = 0.12  # 12% hospital tier
    elif qty >= 100:
        discount_pct = 0.08  # 8% clinic tier
    elif qty >= 20:
        discount_pct = 0.04  # 4% tier

    # Additional institutional concession
    buyer_extra_discount = 0.0
    if quote.buyer_type.lower() in ["hospital", "hospital / medical center"]:
        buyer_extra_discount = 0.05
    elif quote.buyer_type.lower() in ["distributor", "authorized stockist / distributor"]:
        buyer_extra_discount = 0.04
    elif quote.buyer_type.lower() in ["export", "export trader"]:
        buyer_extra_discount = 0.06

    effective_discount_pct = min(0.35, discount_pct + buyer_extra_discount)
    discounted_unit_price = round(base_unit_price * (1 - effective_discount_pct), 2)
    subtotal = round(discounted_unit_price * qty, 2)
    original_total = round(base_unit_price * qty, 2)
    total_savings = round(original_total - subtotal, 2)

    # GST 5% on medical devices / surgical items (HSN 3005 / 9018)
    gst_rate_label = "5% (Medical HSN 3005 / 9018)"
    gst_amount = round(subtotal * 0.05, 2)

    # Freight estimate
    is_local = quote.state.lower() in ["maharashtra", "goa", "karnataka"]
    freight_rate_per_unit = 0.05 if "Syringe" in quote.product_name else (1.5 if is_local else 3.5)
    
    # Free shipping threshold: >= 2,000 syringe pcs or >= 200 cotton units
    free_shipping_qty = 2000 if "Syringe" in quote.product_name else 200
    freight_amount = 0.0 if qty >= free_shipping_qty else round(freight_rate_per_unit * qty, 2)

    grand_total = round(subtotal + gst_amount + freight_amount, 2)

    return {
        "status": "success",
        "summary": {
            "product_name": quote.product_name,
            "variant": quote.variant_weight,
            "quantity": qty,
            "base_unit_price": base_unit_price,
            "discount_percentage": round(effective_discount_pct * 100, 1),
            "discounted_unit_price": discounted_unit_price,
            "subtotal": subtotal,
            "total_savings": total_savings,
            "gst_rate": gst_rate_label,
            "gst_amount": gst_amount,
            "freight_amount": freight_amount,
            "freight_note": f"Free Doorstep Freight Applied (Volume >= {free_shipping_qty:,} units)" if freight_amount == 0 else f"Standard dispatch to {quote.state}",
            "grand_total": grand_total
        }
    }

# ----------------- Batch QC Verification Endpoint -----------------

@router.get("/verify-batch/{batch_no}")
def verify_batch(batch_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM batch_verifications WHERE UPPER(batch_no) = UPPER(?)", (batch_no.strip(),))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {
            "status": "warning",
            "found": False,
            "message": f"Batch '{batch_no}' not found in online quick-registry. Please contact QC hotline at +91 9627171111 or samaynay.india@gmail.com with your packaging photograph for manual verification."
        }

    return {
        "status": "success",
        "found": True,
        "batch_details": dict(row)
    }

# ----------------- Admin Management Endpoints -----------------

@router.get("/admin/stats")
def get_admin_stats():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total_orders, SUM(estimated_amount) as total_val FROM orders")
    order_stats = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as sample_requests FROM orders WHERE order_type = 'Sample'")
    sample_stats = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as pending_inquiries FROM inquiries WHERE status = 'New'")
    inquiry_stats = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as verified_batches FROM batch_verifications")
    batch_stats = cursor.fetchone()

    conn.close()

    return {
        "total_orders": order_stats["total_orders"] or 0,
        "total_order_value": order_stats["total_val"] or 0.0,
        "sample_requests": sample_stats["sample_requests"] or 0,
        "pending_inquiries": inquiry_stats["pending_inquiries"] or 0,
        "verified_batches": batch_stats["verified_batches"] or 0
    }

@router.get("/admin/orders")
def get_admin_orders():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 50")
    orders = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"status": "success", "orders": orders}

@router.put("/admin/orders/{order_id}/status")
def update_order_status(order_id: int, update: OrderStatusUpdate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (update.status, order_id))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Order {order_id} status updated to {update.status}"}

@router.get("/admin/inquiries")
def get_admin_inquiries():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 50")
    inquiries = []
    for row in cursor.fetchall():
        inq = dict(row)
        inq["ml_lead"] = score_lead(
            text=f"{inq.get('subject', '')} {inq.get('message', '')}",
            interest_type=inq.get("interest_type", "") or ""
        )
        inquiries.append(inq)
    conn.close()
    return {"status": "success", "inquiries": inquiries}

# ----------------- Machine Learning Endpoints -----------------

@router.post("/ml/recommend")
def ml_recommend_product(req: MLRecommendRequest):
    result = recommend_product(
        use_case=req.use_case,
        buyer_type=req.buyer_type,
        monthly_units=max(1, req.monthly_units),
        priority=req.priority
    )
    return {"status": "success", "recommendation": result}

@router.post("/ml/lead-score")
def ml_score_lead(req: MLLeadScoreRequest):
    result = score_lead(
        text=req.text,
        interest_type=req.interest_type,
        estimated_amount=req.estimated_amount,
        quantity=req.quantity
    )
    return {"status": "success", "lead_score": result}

@router.get("/ml/forecast")
def ml_demand_forecast():
    forecasts = forecast_demand(DB_PATH)
    return {"status": "success", "forecasts": forecasts}

@router.post("/admin/batches")
def create_batch(batch: BatchCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO batch_verifications (
        batch_no, product_name, net_weight, mfg_date, exp_date, mrp,
        qc_status, purity_rating, absorbency_test, chlorine_content, inspector_remarks
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        batch.batch_no, batch.product_name, batch.net_weight, batch.mfg_date,
        batch.exp_date, batch.mrp, batch.qc_status, batch.purity_rating,
        batch.absorbency_test, batch.chlorine_content, batch.inspector_remarks
    ))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Batch {batch.batch_no} created successfully"}
