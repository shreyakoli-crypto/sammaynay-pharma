import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "sammaynay.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(force_reseed=False):
    conn = get_db()
    cursor = conn.cursor()

    if force_reseed:
        cursor.execute("DROP TABLE IF EXISTS products")
        cursor.execute("DROP TABLE IF EXISTS batch_verifications")

    # Products Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        brand TEXT NOT NULL DEFAULT 'Bpair',
        category TEXT NOT NULL, -- 'Absorbent Cotton' or 'Sterile Syringes'
        tagline TEXT,
        description TEXT,
        features TEXT, -- JSON array
        specifications TEXT, -- JSON object
        applications TEXT, -- JSON array
        variants TEXT, -- JSON array of weight/packaging options
        packaging_options TEXT, -- JSON array
        outer_box TEXT, -- JSON object (dimensions, inner boxes, total units, weight)
        container_capacity TEXT, -- JSON object (20ft, 40ft, 40ft HC)
        base_price REAL DEFAULT 0.0,
        image_url TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Orders & Sample Requests Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_code TEXT UNIQUE NOT NULL,
        customer_name TEXT NOT NULL,
        organization TEXT,
        organization_type TEXT,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        product_name TEXT NOT NULL,
        variant TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        order_type TEXT NOT NULL DEFAULT 'Wholesale', -- Wholesale / Sample / Export / Direct
        shipping_address TEXT NOT NULL,
        city TEXT NOT NULL,
        state TEXT NOT NULL,
        pincode TEXT NOT NULL,
        estimated_amount REAL DEFAULT 0.0,
        status TEXT NOT NULL DEFAULT 'Pending', -- Pending / Processing / Dispatched / Delivered / Cancelled
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # B2B Contact Inquiries Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inquiries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        organization TEXT,
        interest_type TEXT, -- Dealership / Hospital Supply / Export / Custom Packaging / Syringe Bulk
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'New', -- New / In Review / Contacted / Resolved
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Batch Verification QC Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS batch_verifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_no TEXT UNIQUE NOT NULL,
        product_name TEXT NOT NULL,
        net_weight TEXT NOT NULL,
        mfg_date TEXT NOT NULL,
        exp_date TEXT NOT NULL,
        mrp TEXT NOT NULL,
        qc_status TEXT NOT NULL DEFAULT 'PASSED',
        purity_rating TEXT NOT NULL DEFAULT '100% Organic Surgical Grade',
        absorbency_test TEXT NOT NULL DEFAULT 'Pass (< 3 sec sinking rate)',
        chlorine_content TEXT NOT NULL DEFAULT '0.00% (Chlorine Free)',
        inspector_remarks TEXT NOT NULL DEFAULT 'Complies with Pharmacopeia Standards IP/BP/USP'
    )
    """)

    conn.commit()

    # Seed Initial Data if empty
    cursor.execute("SELECT COUNT(*) as count FROM products")
    if cursor.fetchone()["count"] == 0:
        seed_products = [
            # 1. Bpair Cotton Roll
            (
                "Bpair Absorbent Cotton Roll (Standard)",
                "Bpair",
                "Absorbent Cotton",
                "Thin & Even Layer, Feather Soft Touch with Super Absorbency",
                "Engineered with 100% natural organic cotton fibers through a fully automated hygienic process. Offers superior breathability, smooth texture, and is completely chlorine & lint free.",
                json.dumps([
                    "100% Natural Cotton Fibers",
                    "Super Absorbency & Quick Diffusion",
                    "Lint Free & Zero Particle Shedding",
                    "Hygienically Processed with Automated Machinery",
                    "Chlorine Free & Eco-friendly Bleaching",
                    "Skin-Friendly & Hypoallergenic",
                    "Thin & Even Layering Structure"
                ]),
                json.dumps({
                    "Material": "100% Certified Organic Cotton",
                    "Layering": "Thin & Micro-Uniform",
                    "Texture": "Feather Soft Non-Irritant",
                    "Sterilization": "Sterilize before surgical use if required",
                    "Standards": "Pharmacopeia Grade (IP / BP Compliant)",
                    "Origin": "Manufactured at Kagal 5 Star MIDC, Kolhapur"
                }),
                json.dumps([
                    {"title": "Hospitals & Clinics", "desc": "Wound dressing, surgical prep, antiseptic application, and clinical hygiene."},
                    {"title": "Baby Care", "desc": "Ultra-soft, hypoallergenic cleaning for newborn delicate skin and diaper changes."},
                    {"title": "First Aid", "desc": "Essential emergency kit sterile padding, cleaning cuts, and bleeding control."},
                    {"title": "Beauty & Salon Care", "desc": "Toner application, makeup removal, nail care, and facial treatments."},
                    {"title": "Female Hygiene", "desc": "Natural, breathable personal hygiene and postpartum care padding."}
                ]),
                json.dumps([
                    {"weight": "100g", "price": 45.0, "code": "BP-100G", "mrp": 55.0},
                    {"weight": "200g", "price": 85.0, "code": "BP-200G", "mrp": 105.0},
                    {"weight": "300g", "price": 125.0, "code": "BP-300G", "mrp": 150.0},
                    {"weight": "500g", "price": 200.0, "code": "BP-500G", "mrp": 245.0},
                    {"weight": "1000g (1 Kg Hospital Pack)", "price": 380.0, "code": "BP-1KG", "mrp": 460.0}
                ]),
                json.dumps([
                    {"type": "Standard Roll", "description": "Sealed moisture-resistant polythene wrapper", "availability": "Available"},
                    {"type": "Export Master Carton", "description": "Heavy duty 5-ply corrugated carton", "availability": "Available"}
                ]),
                json.dumps({
                    "dimensions": "2.40 ft x 1.50 ft x 1.20 ft",
                    "gross_weight": "12.50 kg",
                    "net_weight": "10.00 kg",
                    "volume": "4.32 cu ft",
                    "inner_structure": "20 Packs x 500g",
                    "total_units": "20 Packs (10 Kg Net)"
                }),
                json.dumps({
                    "c20ft": {"boxes": 380, "units": 7600, "weight": "4,750 kg"},
                    "c40ft": {"boxes": 820, "units": 16400, "weight": "10,250 kg"},
                    "c40hc": {"boxes": 890, "units": 17800, "weight": "11,125 kg"}
                }),
                45.0,
                "/static/img/product_roll.png",
                1
            ),
            # 2. Bpair Zigzag Cotton
            (
                "Bpair Zigzag Pleated Cotton",
                "Bpair",
                "Absorbent Cotton",
                "Continuous Zigzag Fold for Easy Dispensing & Hospital Efficiency",
                "Pre-pleated surgical grade absorbent cotton folded in accordion style for rapid tear-off in emergency rooms, clinics, and laboratories.",
                json.dumps([
                    "Pre-cut Accordion Zigzag Pleats",
                    "Hands-free Single Pull Dispensing",
                    "High Capillary Liquid Absorbency",
                    "100% Organic Chlorine-Free Cotton"
                ]),
                json.dumps({
                    "Material": "100% Organic Natural Fibers",
                    "Format": "Zigzag Continuous Pleated",
                    "Application": "Medical / Dermatology / Clinical",
                    "Shelf Life": "36 Months from Date of Mfg."
                }),
                json.dumps([
                    {"title": "Hospitals & ER", "desc": "Fast pull without tangling in critical care units."},
                    {"title": "Diagnostic Labs", "desc": "Phlebotomy swab and blood sample wiping."}
                ]),
                json.dumps([
                    {"weight": "200g Pleat", "price": 95.0, "code": "BP-ZZ-200", "mrp": 115.0},
                    {"weight": "500g Pleat", "price": 220.0, "code": "BP-ZZ-500", "mrp": 270.0}
                ]),
                json.dumps([{"type": "Zigzag Accordion Pack", "description": "Dispenser-ready polybag", "availability": "Available"}]),
                json.dumps({"dimensions": "2.20 ft x 1.40 ft x 1.10 ft", "gross_weight": "11.00 kg", "net_weight": "10.00 kg", "volume": "3.38 cu ft", "inner_structure": "20 Packs x 500g", "total_units": "20 Packs"}),
                json.dumps({"c20ft": {"boxes": 410, "units": 8200, "weight": "4,510 kg"}, "c40ft": {"boxes": 890, "units": 17800, "weight": "9,790 kg"}, "c40hc": {"boxes": 940, "units": 18800, "weight": "10,340 kg"}}),
                95.0,
                "/static/img/zigzag.png",
                1
            ),
            # 3. PRO 2ml Disposable Syringe
            (
                "2ml Disposable Syringe",
                "PRO Syringe",
                "Sterile Syringes",
                "Medical Grade Sterile Syringes - Product Catalogue",
                "Premium quality medical syringes engineered with clear barrel, precise graduation marks, smooth plunger action for accurate dosing, and single-use disposable safety.",
                json.dumps([
                    "EO Sterilized & Non-Pyrogenic",
                    "Latex-Free Hypoallergenic Gasket",
                    "CE Certified & ISO 13485 Compliant",
                    "Clear Barrel with Precise Graduation Marks",
                    "Smooth Plunger Action for Accurate Dosing",
                    "Compatible with Standard Medical Needles",
                    "Available in Blister Pack or Bulk Loose"
                ]),
                json.dumps({
                    "Capacity": "2ml",
                    "Needle Size Options": "18G, 21G, 22G, 23G, 24G, 30G",
                    "Luer Type": "Luer Lock / Luer Slip",
                    "Sterilization": "EO (Ethylene Oxide) Sterilized",
                    "Material": "Medical Grade PP (Polypropylene)",
                    "Shelf Life": "5 Years",
                    "Certifications": "ISO 13485, CE, Latex-Free"
                }),
                json.dumps([
                    {"title": "Intramuscular & Subcutaneous Injections", "desc": "Standard pediatric & adult medication administration."},
                    {"title": "Vaccination Drives", "desc": "Precise volume dosing with zero leakage."},
                    {"title": "Diagnostic Blood Sampling", "desc": "Smooth draw without hemolysis."}
                ]),
                json.dumps([
                    {"weight": "With Needle (Blister Pack)", "price": 2.80, "code": "PRO-SY-2ML-WN", "mrp": 5.00},
                    {"weight": "Without Needle (Blister Pack)", "price": 2.40, "code": "PRO-SY-2ML-SN", "mrp": 4.50},
                    {"weight": "Bulk Loose (With Needle)", "price": 2.50, "code": "PRO-SY-2ML-BWN", "mrp": 4.00},
                    {"weight": "Bulk Loose (Without Needle)", "price": 2.10, "code": "PRO-SY-2ML-BSN", "mrp": 3.80}
                ]),
                json.dumps([
                    {"type": "With Needle", "description": "Syringe with attached sterile needle", "availability": "Available"},
                    {"type": "Without Needle", "description": "Syringe only (Luer Lock / Luer Slip)", "availability": "Available"},
                    {"type": "Bulk Loose (With Needle)", "description": "Non-individual packaging with needle", "availability": "Available"},
                    {"type": "Bulk Loose (Without Needle)", "description": "Non-individual packaging without needle", "availability": "Available"}
                ]),
                json.dumps({
                    "length": "2.75 ft",
                    "width": "1.17 ft",
                    "height": "1.13 ft",
                    "dimensions": "2.75 ft x 1.17 ft x 1.13 ft",
                    "gross_weight": "17.00 kg",
                    "net_weight": "16.00 kg",
                    "volume": "3.61 cu ft",
                    "inner_boxes": "20 Boxes",
                    "units_per_inner_box": "100 Pcs",
                    "total_units": "2,000 Pcs"
                }),
                json.dumps({
                    "c20ft": {"boxes": 354, "units": 708000, "weight": "4,454 kg"},
                    "c40ft": {"boxes": 797, "units": 1594000, "weight": "10,047 kg"},
                    "c40hc": {"boxes": 842, "units": 1684000, "weight": "10,608 kg"}
                }),
                2.80,
                "/static/img/syringe_2ml.png",
                1
            ),
            # 4. PRO 3ml Disposable Syringe
            (
                "3ml Disposable Syringe",
                "PRO Syringe",
                "Sterile Syringes",
                "Medical Grade Sterile Syringes - Product Catalogue",
                "Premium quality 3ml medical syringes with clear barrel, smooth plunger action, compatible with standard needles, and single-use disposable safety.",
                json.dumps([
                    "EO Sterilized & Non-Pyrogenic",
                    "Latex-Free Hypoallergenic Gasket",
                    "CE Certified & ISO 13485 Compliant",
                    "Clear Barrel with Precise Graduation Marks",
                    "Smooth Plunger Action for Accurate Dosing",
                    "Compatible with Standard Medical Needles",
                    "Available in Blister Pack or Bulk Loose"
                ]),
                json.dumps({
                    "Capacity": "3ml",
                    "Needle Size Options": "18G, 21G, 22G, 23G, 24G, 30G",
                    "Luer Type": "Luer Lock / Luer Slip",
                    "Sterilization": "EO (Ethylene Oxide) Sterilized",
                    "Material": "Medical Grade PP (Polypropylene)",
                    "Shelf Life": "5 Years",
                    "Certifications": "ISO 13485, CE, Latex-Free"
                }),
                json.dumps([
                    {"title": "General Hospital Administration", "desc": "Antibiotics, pain management, and anesthesia dosing."},
                    {"title": "Emergency Medicine", "desc": "Fast action plunger for acute care injections."}
                ]),
                json.dumps([
                    {"weight": "With Needle (Blister Pack)", "price": 3.20, "code": "PRO-SY-3ML-WN", "mrp": 5.50},
                    {"weight": "Without Needle (Blister Pack)", "price": 2.70, "code": "PRO-SY-3ML-SN", "mrp": 5.00},
                    {"weight": "Bulk Loose (With Needle)", "price": 2.90, "code": "PRO-SY-3ML-BWN", "mrp": 4.50},
                    {"weight": "Bulk Loose (Without Needle)", "price": 2.40, "code": "PRO-SY-3ML-BSN", "mrp": 4.00}
                ]),
                json.dumps([
                    {"type": "With Needle", "description": "Syringe with attached sterile needle", "availability": "Available"},
                    {"type": "Without Needle", "description": "Syringe only (Luer Lock / Luer Slip)", "availability": "Available"},
                    {"type": "Bulk Loose (With Needle)", "description": "Non-individual packaging with needle", "availability": "Available"},
                    {"type": "Bulk Loose (Without Needle)", "description": "Non-individual packaging without needle", "availability": "Available"}
                ]),
                json.dumps({
                    "length": "1.95 ft",
                    "width": "1.58 ft",
                    "height": "1.58 ft",
                    "dimensions": "1.95 ft x 1.58 ft x 1.58 ft",
                    "gross_weight": "17.00 kg",
                    "net_weight": "16.00 kg",
                    "volume": "4.87 cu ft",
                    "inner_boxes": "20 Boxes",
                    "units_per_inner_box": "100 Pcs",
                    "total_units": "2,000 Pcs"
                }),
                json.dumps({
                    "c20ft": {"boxes": 354, "units": 708000, "weight": "4,454 kg"},
                    "c40ft": {"boxes": 797, "units": 1594000, "weight": "10,047 kg"},
                    "c40hc": {"boxes": 842, "units": 1684000, "weight": "10,608 kg"}
                }),
                3.20,
                "/static/img/syringe_3ml.png",
                1
            ),
            # 5. PRO 5ml Disposable Syringe
            (
                "5ml Disposable Syringe",
                "PRO Syringe",
                "Sterile Syringes",
                "Medical Grade Sterile Syringes - Product Catalogue",
                "Precision & reliability 5ml syringes engineered with medical grade PP, EO sterilization, smooth plunger action, and ISO 13485 compliance.",
                json.dumps([
                    "EO Sterilized & Non-Pyrogenic",
                    "Latex-Free Hypoallergenic Gasket",
                    "CE Certified & ISO 13485 Compliant",
                    "Clear Barrel with Precise Graduation Marks",
                    "Smooth Plunger Action for Accurate Dosing",
                    "Compatible with Standard Medical Needles",
                    "Available in Blister Pack or Bulk Loose"
                ]),
                json.dumps({
                    "Capacity": "5ml",
                    "Needle Size Options": "18G, 21G, 22G, 23G, 24G, 30G",
                    "Luer Type": "Luer Lock / Luer Slip",
                    "Sterilization": "EO (Ethylene Oxide) Sterilized",
                    "Material": "Medical Grade PP (Polypropylene)",
                    "Shelf Life": "5 Years",
                    "Certifications": "ISO 13485, CE, Latex-Free"
                }),
                json.dumps([
                    {"title": "IV Cannula & Port Flushing", "desc": "Saline and heparin flushes in ICU and wards."},
                    {"title": "Reconstitution of Lyophilized Drugs", "desc": "Accurate diluent measurement."}
                ]),
                json.dumps([
                    {"weight": "With Needle (Blister Pack)", "price": 4.50, "code": "PRO-SY-5ML-WN", "mrp": 7.00},
                    {"weight": "Without Needle (Blister Pack)", "price": 3.90, "code": "PRO-SY-5ML-SN", "mrp": 6.50},
                    {"weight": "Bulk Loose (With Needle)", "price": 4.10, "code": "PRO-SY-5ML-BWN", "mrp": 6.00},
                    {"weight": "Bulk Loose (Without Needle)", "price": 3.50, "code": "PRO-SY-5ML-BSN", "mrp": 5.50}
                ]),
                json.dumps([
                    {"type": "With Needle", "description": "Syringe with attached sterile needle", "availability": "Available"},
                    {"type": "Without Needle", "description": "Syringe only (Luer Lock / Luer Slip)", "availability": "Available"},
                    {"type": "Bulk Loose (With Needle)", "description": "Non-individual packaging with needle", "availability": "Available"},
                    {"type": "Bulk Loose (Without Needle)", "description": "Non-individual packaging without needle", "availability": "Available"}
                ]),
                json.dumps({
                    "length": "2.83 ft",
                    "width": "1.23 ft",
                    "height": "1.38 ft",
                    "dimensions": "2.83 ft x 1.23 ft x 1.38 ft",
                    "gross_weight": "15.160 kg",
                    "net_weight": "14.160 kg",
                    "volume": "4.84 cu ft",
                    "inner_boxes": "20 Boxes",
                    "units_per_inner_box": "100 Pcs",
                    "total_units": "2,000 Pcs"
                }),
                json.dumps({
                    "c20ft": {"boxes": 267, "units": 534000, "weight": "4,002 kg"},
                    "c40ft": {"boxes": 601, "units": 1202000, "weight": "9,005 kg"},
                    "c40hc": {"boxes": 634, "units": 1268000, "weight": "9,505 kg"}
                }),
                4.50,
                "/static/img/syringe_5ml.png",
                1
            ),
            # 6. PRO 10ml Disposable Syringe
            (
                "10ml Disposable Syringe",
                "PRO Syringe",
                "Sterile Syringes",
                "Medical Grade Sterile Syringes - Product Catalogue",
                "High-volume 10ml medical syringes with prominent graduation marks, EO sterilization, smooth draw, and non-pyrogenic medical grade PP.",
                json.dumps([
                    "EO Sterilized & Non-Pyrogenic",
                    "Latex-Free Hypoallergenic Gasket",
                    "CE Certified & ISO 13485 Compliant",
                    "Clear Barrel with Precise Graduation Marks",
                    "Smooth Plunger Action for Accurate Dosing",
                    "Compatible with Standard Needles",
                    "Available in Blister Pack or Bulk Loose"
                ]),
                json.dumps({
                    "Capacity": "10ml",
                    "Needle Size Options": "18G, 21G, 22G, 23G, 24G",
                    "Luer Type": "Luer Lock / Luer Slip",
                    "Sterilization": "EO (Ethylene Oxide) Sterilized",
                    "Material": "Medical Grade PP (Polypropylene)",
                    "Shelf Life": "5 Years",
                    "Certifications": "ISO 13485, CE, Latex-Free"
                }),
                json.dumps([
                    {"title": "Large Volume Blood Draw", "desc": "Multi-vial laboratory sampling without multiple punctures."},
                    {"title": "Enteral Feeding & Irrigation", "desc": "Wound irrigation and medication infusion pumps."}
                ]),
                json.dumps([
                    {"weight": "With Needle (Blister Pack)", "price": 6.80, "code": "PRO-SY-10ML-WN", "mrp": 10.00},
                    {"weight": "Without Needle (Blister Pack)", "price": 5.90, "code": "PRO-SY-10ML-SN", "mrp": 9.00},
                    {"weight": "Bulk Loose (With Needle)", "price": 6.20, "code": "PRO-SY-10ML-BWN", "mrp": 8.50},
                    {"weight": "Bulk Loose (Without Needle)", "price": 5.30, "code": "PRO-SY-10ML-BSN", "mrp": 8.00}
                ]),
                json.dumps([
                    {"type": "With Needle", "description": "Syringe with attached sterile needle", "availability": "Available"},
                    {"type": "Without Needle", "description": "Syringe only (Luer Lock / Luer Slip)", "availability": "Available"},
                    {"type": "Bulk Loose (With Needle)", "description": "Non-individual packaging with needle", "availability": "Available"},
                    {"type": "Bulk Loose (Without Needle)", "description": "Non-individual packaging without needle", "availability": "Available"}
                ]),
                json.dumps({
                    "length": "2.54 ft",
                    "width": "1.42 ft",
                    "height": "1.08 ft",
                    "dimensions": "2.54 ft x 1.42 ft x 1.08 ft",
                    "gross_weight": "13.700 kg",
                    "net_weight": "12.600 kg",
                    "volume": "3.90 cu ft",
                    "inner_boxes": "20 Boxes",
                    "units_per_inner_box": "50 Pcs",
                    "total_units": "1,000 Pcs"
                }),
                json.dumps({
                    "c20ft": {"boxes": 328, "units": 328000, "weight": "3,754 kg"},
                    "c40ft": {"boxes": 738, "units": 738000, "weight": "8,467 kg"},
                    "c40hc": {"boxes": 779, "units": 779000, "weight": "8,946 kg"}
                }),
                6.80,
                "/static/img/syringe_10ml.png",
                1
            )
        ]

        cursor.executemany("""
        INSERT INTO products (name, brand, category, tagline, description, features, specifications, applications, variants, packaging_options, outer_box, container_capacity, base_price, image_url, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_products)

    # Seed Batch Verification Data
    cursor.execute("SELECT COUNT(*) as count FROM batch_verifications")
    if cursor.fetchone()["count"] == 0:
        seed_batches = [
            ("SP-2026-B01", "Bpair Absorbent Cotton Roll (500g)", "500g Net", "01/2026", "12/2028", "₹245.00", "PASSED", "100% Organic Medical Grade", "Pass (< 2.8 sec)", "0.00% (Chlorine Free)", "Certified by QA Lead - Kagal Unit"),
            ("SP-2026-B02", "Bpair Absorbent Cotton Roll (1000g)", "1000g Net", "02/2026", "01/2029", "₹460.00", "PASSED", "100% Organic Medical Grade", "Pass (< 2.5 sec)", "0.00% (Chlorine Free)", "Certified by QA Lead - Kagal Unit"),
            ("PRO-2026-SY02", "PRO 2ml Disposable Syringe (With Needle 23G)", "2,000 Pcs Master Carton", "02/2026", "01/2031", "₹5.00/pc", "PASSED", "Medical Grade PP (EO Sterilized)", "Pass (Smooth Plunger 0.8N)", "100% Latex Free & CE Certified", "Certified ISO 13485 QA Lead"),
            ("PRO-2026-SY05", "PRO 5ml Disposable Syringe (Luer Lock 22G)", "2,000 Pcs Master Carton", "02/2026", "01/2031", "₹7.00/pc", "PASSED", "Medical Grade PP (EO Sterilized)", "Pass (Leakage Free 300kPa)", "100% Latex Free & CE Certified", "Certified ISO 13485 QA Lead"),
            ("PRO-2026-SY10", "PRO 10ml Disposable Syringe (50 Pcs Box)", "1,000 Pcs Master Carton", "03/2026", "02/2031", "₹10.00/pc", "PASSED", "Medical Grade PP (EO Sterilized)", "Pass (Volume Graduation ±1.5%)", "100% Latex Free & CE Certified", "Certified ISO 13485 QA Lead")
        ]
        cursor.executemany("""
        INSERT INTO batch_verifications (batch_no, product_name, net_weight, mfg_date, exp_date, mrp, qc_status, purity_rating, absorbency_test, chlorine_content, inspector_remarks)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_batches)

    # Seed Initial Demo Inquiries & Orders
    cursor.execute("SELECT COUNT(*) as count FROM inquiries")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
        INSERT INTO inquiries (name, email, phone, organization, interest_type, subject, message, status)
        VALUES 
        ('Dr. Arvind Patil', 'arvind.patil@lifelinehospital.org', '+91 9823012345', 'Lifeline Multi-speciality Hospital', 'Hospital Supply', 'Bulk Supply Requirement for 500g Cotton & 5ml PRO Syringes', 'We require monthly delivery of 500 units cotton rolls and 50,000 units of 5ml sterile disposable syringes. Please provide hospital contract quotation.', 'In Review'),
        ('Sunita Deshmukh', 'purchase@maharashtrapharma.com', '+91 9765432109', 'Maharashtra Pharma Distributors', 'Dealership', 'Authorized Regional Distributorship for PRO Syringes & Bpair Cotton', 'Interested in becoming authorized stockist for both cotton and sterile syringe divisions in Western Maharashtra.', 'New'),
        ('Ahmed Al-Mansoor', 'procurement@gulfmed.ae', '+971 50 1234567', 'Gulf Medical Supplies LLC', 'Export', 'Full Container Load (40ft HC) 2ml & 5ml Syringe Export', 'Inquiry for 40ft High Cube container of 2ml and 5ml disposable syringes (CE certified, ISO 13485, blister pack with 23G needle) for UAE healthcare ministry supply.', 'New')
        """)

    cursor.execute("SELECT COUNT(*) as count FROM orders")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("""
        INSERT INTO orders (tracking_code, customer_name, organization, organization_type, email, phone, product_name, variant, quantity, order_type, shipping_address, city, state, pincode, estimated_amount, status, notes)
        VALUES 
        ('SMP-849201', 'Dr. Rajesh Sharma', 'City Care Clinic', 'Clinic', 'rajesh.care@gmail.com', '+91 9845012345', 'Bpair Absorbent Cotton Roll (Standard)', '500g', 50, 'Wholesale', 'Shop 4, Gandhi Chowk', 'Kolhapur', 'Maharashtra', '416002', 10000.0, 'Processing', 'Urgent hospital stock'),
        ('SMP-SAMPLE-312', 'Kiran Mehta', 'Mehta Diagnostics', 'Diagnostic Center', 'kiran@mehtalabs.in', '+91 9922001122', '2ml Disposable Syringe', 'With Needle (Blister Pack)', 100, 'Sample', 'Plot 12, Shivaji Nagar', 'Pune', 'Maharashtra', '411005', 0.0, 'Dispatched', 'Free Evaluation Sample Box (100 Pcs)'),
        ('SMP-EXP-9901', 'Global Health Corp', 'Global Health Distributors', 'Export', 'trade@globalhealth.com', '+1 312 555 0199', '5ml Disposable Syringe', 'With Needle (Blister Pack)', 534000, 'Export', 'Port of Nhava Sheva', 'Mumbai', 'Maharashtra', '400707', 2136000.0, 'Processing', '20ft Container Load (267 Outer Boxes)')
        """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db(force_reseed=True)
    print("Database re-initialized and seeded with PRO Syringes & Bpair Cotton at:", DB_PATH)
