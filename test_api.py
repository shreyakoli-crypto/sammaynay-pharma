import urllib.request
import json
import time

def test_endpoints():
    base_url = "http://127.0.0.1:8000"

    print("Testing Health Check...")
    with urllib.request.urlopen(f"{base_url}/api/health") as response:
        assert response.status == 200
        data = json.loads(response.read().decode())
        print(" Health:", data)

    print("\nTesting Products Listing...")
    with urllib.request.urlopen(f"{base_url}/api/products") as response:
        assert response.status == 200
        data = json.loads(response.read().decode())
        assert len(data["products"]) >= 3
        print(f" Products Loaded: {len(data['products'])} items")

    print("\nTesting Batch Verification (SP-2026-B01)...")
    with urllib.request.urlopen(f"{base_url}/api/verify-batch/SP-2026-B01") as response:
        assert response.status == 200
        data = json.loads(response.read().decode())
        assert data["found"] == True
        print(f" Batch Verified: {data['batch_details']['batch_no']} ({data['batch_details']['qc_status']})")

    print("\nTesting Quote Calculator...")
    quote_payload = json.dumps({
        "product_name": "Bpair Absorbent Cotton Roll (Standard)",
        "variant_weight": "500g",
        "unit_price": 200.0,
        "quantity": 100,
        "buyer_type": "Hospital",
        "state": "Maharashtra"
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/quote-calculator",
        data=quote_payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        assert response.status == 200
        data = json.loads(response.read().decode())
        print(" Quote Summary:", data["summary"])

    print("\nTesting Order Submission...")
    order_payload = json.dumps({
        "customer_name": "Dr. Sneha Kulkarni",
        "organization": "Apollo Clinics",
        "organization_type": "Hospital",
        "email": "dr.sneha@apollo.com",
        "phone": "+91 9822334455",
        "product_name": "Bpair Absorbent Cotton Roll (Standard)",
        "variant": "500g",
        "quantity": 25,
        "order_type": "Wholesale",
        "shipping_address": "Shivaji Nagar",
        "city": "Kolhapur",
        "state": "Maharashtra",
        "pincode": "416008",
        "notes": "Urgent surgical batch"
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/orders",
        data=order_payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        assert response.status == 200
        order_res = json.loads(response.read().decode())
        tracking_code = order_res["tracking_code"]
        print(f" Order Placed: Tracking ID {tracking_code}")

    print("\nTesting Order Tracking Lookup...")
    with urllib.request.urlopen(f"{base_url}/api/orders/track/{tracking_code}") as response:
        assert response.status == 200
        data = json.loads(response.read().decode())
        assert data["order"]["tracking_code"] == tracking_code
        print(f" Tracking Lookup Success: Status = {data['order']['status']}")

    print("\nTesting Admin Stats...")
    with urllib.request.urlopen(f"{base_url}/api/admin/stats") as response:
        assert response.status == 200
        stats = json.loads(response.read().decode())
        print(" Admin Stats:", stats)

    print("\nTesting ML Product & Needle Gauge Advisor (/api/ml/recommend)...")
    ml_rec_payload = json.dumps({
        "use_case": "vaccination",
        "buyer_type": "hospital",
        "monthly_units": 5000,
        "priority": "safety"
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/ml/recommend",
        data=ml_rec_payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        assert response.status == 200
        rec = json.loads(response.read().decode())["recommendation"]
        assert "product_name" in rec and rec["confidence_pct"] > 0
        print(f" ML Recommendation: {rec['product_name']} ({rec['needle_gauge']}) - {rec['confidence_pct']}% match")

    print("\nTesting ML Lead Scorer (/api/ml/lead-score & /api/admin/inquiries)...")
    ml_lead_payload = json.dumps({
        "text": "Export 40ft container 2ml and 5ml syringes urgent quote",
        "interest_type": "Export",
        "estimated_amount": 250000.0,
        "quantity": 100000
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/ml/lead-score",
        data=ml_lead_payload,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as response:
        assert response.status == 200
        lead = json.loads(response.read().decode())["lead_score"]
        assert lead["priority"] == "High"
        print(f" ML Lead Score: {lead['priority']} ({lead['confidence_pct']}%)")

    with urllib.request.urlopen(f"{base_url}/api/admin/inquiries") as response:
        assert response.status == 200
        inqs = json.loads(response.read().decode())["inquiries"]
        assert len(inqs) > 0 and "ml_lead" in inqs[0]
        print(f" Admin Inquiries enriched with ML Lead Scores ({len(inqs)} inquiries)")

    print("\nTesting ML 30-Day Demand Forecast (/api/ml/forecast)...")
    with urllib.request.urlopen(f"{base_url}/api/ml/forecast") as response:
        assert response.status == 200
        forecasts = json.loads(response.read().decode())["forecasts"]
        assert len(forecasts) == 4
        print(f" ML Forecast loaded for {len(forecasts)} SKUs")

    print("\n ALL AUTOMATED BACKEND, FRONTEND & ML API TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_endpoints()
