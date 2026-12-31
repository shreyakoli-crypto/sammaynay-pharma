// Sammaynay Pharma & Bpair Cotton Application Logic

let productsData = [];
let currentProduct = null;
let selectedVariantIndex = 0;

document.addEventListener("DOMContentLoaded", async () => {
    await fetchProducts();
    setupQuoteCalculator();
    setupMLAdvisor();
    setupBatchVerifier();
    setupOrderTracker();
    setupInquiryForm();
    setupSampleModal();
});

// Toast notification helper
function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    const bgClass = type === "success" ? "bg-emerald-600" : type === "error" ? "bg-rose-600" : "bg-sky-600";
    const icon = type === "success" ? "fa-check-circle" : type === "error" ? "fa-exclamation-circle" : "fa-info-circle";

    toast.className = `${bgClass} text-white px-5 py-3.5 rounded-xl shadow-xl flex items-center space-x-3 text-sm font-medium transition-all transform duration-300 opacity-0 translate-y-2`;
    toast.innerHTML = `
        <i class="fas ${icon} text-lg"></i>
        <span>${message}</span>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.remove("opacity-0", "translate-y-2");
    }, 50);

    setTimeout(() => {
        toast.classList.add("opacity-0", "translate-y-2");
        setTimeout(() => toast.remove(), 300);
    }, 4500);
}

// Fetch products from backend API
async function fetchProducts() {
    try {
        const res = await fetch("/api/products");
        const data = await res.json();
        if (data.status === "success" && data.products.length > 0) {
            productsData = data.products;
            currentProduct = productsData[0];
            renderProductSpotlight();
            populateProductDropdowns();
        }
    } catch (err) {
        console.error("Failed to load products:", err);
        showToast("Notice: Demo products loaded.", "info");
    }
}

// Render the primary Bpair Cotton Spotlight
function renderProductSpotlight() {
    if (!currentProduct) return;

    const variantContainer = document.getElementById("variant-pills");
    const priceDisplay = document.getElementById("spotlight-price");
    const mrpDisplay = document.getElementById("spotlight-mrp");
    const specsContainer = document.getElementById("specs-list");

    if (variantContainer && currentProduct.variants) {
        variantContainer.innerHTML = "";
        currentProduct.variants.forEach((v, idx) => {
            const btn = document.createElement("button");
            const isSelected = idx === selectedVariantIndex;
            btn.className = `px-4 py-2.5 rounded-xl text-sm font-semibold border transition-all duration-200 ${
                isSelected 
                ? "bg-emerald-600 text-white border-emerald-600 shadow-md shadow-emerald-500/20" 
                : "bg-white text-slate-700 border-slate-200 hover:border-emerald-400 hover:bg-emerald-50/40"
            }`;
            btn.innerHTML = `
                <div class="flex items-center space-x-2">
                    <span>${v.weight}</span>
                    <span class="text-xs ${isSelected ? "text-emerald-100" : "text-slate-400"}">₹${v.price}</span>
                </div>
            `;
            btn.onclick = () => {
                selectedVariantIndex = idx;
                renderProductSpotlight();
                updateCalculatorProduct();
            };
            variantContainer.appendChild(btn);
        });
    }

    const currentVariant = currentProduct.variants[selectedVariantIndex] || currentProduct.variants[0];
    if (priceDisplay && currentVariant) {
        priceDisplay.textContent = `₹${currentVariant.price.toFixed(2)}`;
    }
    if (mrpDisplay && currentVariant) {
        mrpDisplay.textContent = `₹${currentVariant.mrp.toFixed(2)}`;
    }

    if (specsContainer && currentProduct.specifications) {
        specsContainer.innerHTML = Object.entries(currentProduct.specifications).map(([key, val]) => `
            <div class="flex justify-between py-2 border-b border-slate-100 text-sm">
                <span class="text-slate-500 font-medium">${key}</span>
                <span class="text-slate-800 font-semibold">${val}</span>
            </div>
        `).join("");
    }
}

function populateProductDropdowns() {
    const calcSelect = document.getElementById("calc-product");
    const sampleSelect = document.getElementById("sample-product");

    if (calcSelect) {
        calcSelect.innerHTML = productsData.map((p, pIdx) => `
            <optgroup label="${p.name}">
                ${p.variants.map((v, vIdx) => `<option value="${pIdx}-${vIdx}">${p.name} - ${v.weight} (₹${v.price})</option>`).join("")}
            </optgroup>
        `).join("");
        calcSelect.onchange = calculateInstantQuote;
    }

    if (sampleSelect) {
        sampleSelect.innerHTML = productsData.map(p => `
            <optgroup label="${p.name}">
                ${p.variants.map(v => `<option value="${p.name} - ${v.weight}">${p.name} - ${v.weight}</option>`).join("")}
            </optgroup>
        `).join("");
    }
}

// Instant B2B Quote Calculator
function setupQuoteCalculator() {
    const qtyInput = document.getElementById("calc-qty");
    const buyerSelect = document.getElementById("calc-buyer-type");
    const stateSelect = document.getElementById("calc-state");

    if (qtyInput) qtyInput.addEventListener("input", calculateInstantQuote);
    if (buyerSelect) buyerSelect.addEventListener("change", calculateInstantQuote);
    if (stateSelect) stateSelect.addEventListener("change", calculateInstantQuote);

    calculateInstantQuote();
}

function updateCalculatorProduct() {
    const calcSelect = document.getElementById("calc-product");
    if (calcSelect) {
        calcSelect.value = `0-${selectedVariantIndex}`;
        calculateInstantQuote();
    }
}

async function calculateInstantQuote() {
    const calcSelect = document.getElementById("calc-product");
    const qtyInput = document.getElementById("calc-qty");
    const buyerSelect = document.getElementById("calc-buyer-type");
    const stateSelect = document.getElementById("calc-state");

    if (!calcSelect || !qtyInput) return;

    const [pIdx, vIdx] = (calcSelect.value || "0-0").split("-").map(Number);
    const prod = productsData[pIdx] || productsData[0];
    if (!prod) return;
    const variant = prod.variants[vIdx] || prod.variants[0];

    const quantity = parseInt(qtyInput.value) || 50;
    const buyerType = buyerSelect ? buyerSelect.value : "Distributor";
    const state = stateSelect ? stateSelect.value : "Maharashtra";

    try {
        const res = await fetch("/api/quote-calculator", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                product_name: prod.name,
                variant_weight: variant.weight,
                unit_price: variant.price,
                quantity: quantity,
                buyer_type: buyerType,
                state: state
            })
        });

        const data = await res.json();
        if (data.status === "success") {
            renderQuoteResults(data.summary);
        }
    } catch (err) {
        console.error("Quote calculation error:", err);
    }
}

function renderQuoteResults(s) {
    document.getElementById("res-unit-price").textContent = `₹${s.discounted_unit_price.toFixed(2)}`;
    document.getElementById("res-discount-badge").textContent = `${s.discount_percentage}% OFF`;
    document.getElementById("res-subtotal").textContent = `₹${s.subtotal.toLocaleString('en-IN')}`;
    document.getElementById("res-gst").textContent = `₹${s.gst_amount.toLocaleString('en-IN')}`;
    document.getElementById("res-freight").textContent = s.freight_amount === 0 ? "FREE" : `₹${s.freight_amount.toLocaleString('en-IN')}`;
    document.getElementById("res-freight-note").textContent = s.freight_note;
    document.getElementById("res-grand-total").textContent = `₹${s.grand_total.toLocaleString('en-IN')}`;
    document.getElementById("res-savings").textContent = `You save ₹${s.total_savings.toLocaleString('en-IN')} with bulk wholesale slab!`;
}

// Batch Authenticity Verification
function setupBatchVerifier() {
    const form = document.getElementById("batch-verify-form");
    const input = document.getElementById("batch-input");
    const resultBox = document.getElementById("batch-result");

    if (form) {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const batchNo = input.value.trim();
            if (!batchNo) {
                showToast("Please enter a Batch Number (e.g. SP-2026-B01)", "error");
                return;
            }

            resultBox.innerHTML = `
                <div class="p-6 text-center text-slate-500">
                    <i class="fas fa-spinner fa-spin text-2xl text-emerald-600 mb-2"></i>
                    <p>Verifying with Central QA Registry...</p>
                </div>
            `;
            resultBox.classList.remove("hidden");

            try {
                const res = await fetch(`/api/verify-batch/${encodeURIComponent(batchNo)}`);
                const data = await res.json();

                if (data.status === "success" && data.found) {
                    const b = data.batch_details;
                    resultBox.innerHTML = `
                        <div class="p-6 rounded-2xl bg-emerald-50/80 border border-emerald-200">
                            <div class="flex items-center space-x-3 mb-4">
                                <div class="w-10 h-10 rounded-full bg-emerald-600 text-white flex items-center justify-center font-bold">
                                    <i class="fas fa-shield-alt text-lg"></i>
                                </div>
                                <div>
                                    <h4 class="font-bold text-emerald-950 text-base">Verified Genuine Product</h4>
                                    <p class="text-xs text-emerald-700 font-medium">Batch No: <span class="font-bold text-emerald-900">${b.batch_no}</span> • Sammaynay Pharma Certified</p>
                                </div>
                                <span class="ml-auto px-3 py-1 bg-emerald-600 text-white text-xs font-bold rounded-full uppercase tracking-wider">
                                    ${b.qc_status}
                                </span>
                            </div>

                            <div class="grid grid-cols-2 md:grid-cols-4 gap-3 bg-white p-4 rounded-xl border border-emerald-100 text-xs mb-3">
                                <div>
                                    <p class="text-slate-400 font-medium">Product / Pack</p>
                                    <p class="font-bold text-slate-800">${b.product_name}</p>
                                </div>
                                <div>
                                    <p class="text-slate-400 font-medium">Mfg / Exp Date</p>
                                    <p class="font-bold text-slate-800">${b.mfg_date} / ${b.exp_date}</p>
                                </div>
                                <div>
                                    <p class="text-slate-400 font-medium">Absorbency QC</p>
                                    <p class="font-bold text-emerald-700">${b.absorbency_test}</p>
                                </div>
                                <div>
                                    <p class="text-slate-400 font-medium">Chlorine Content</p>
                                    <p class="font-bold text-emerald-700">${b.chlorine_content}</p>
                                </div>
                            </div>
                            <p class="text-xs text-slate-500 italic"><i class="fas fa-info-circle mr-1 text-emerald-600"></i> ${b.inspector_remarks} • Kagal 5 Star MIDC Manufacturing Unit</p>
                        </div>
                    `;
                } else {
                    resultBox.innerHTML = `
                        <div class="p-6 rounded-2xl bg-amber-50 border border-amber-200">
                            <div class="flex items-center space-x-3 text-amber-800">
                                <i class="fas fa-exclamation-triangle text-2xl text-amber-600"></i>
                                <div>
                                    <h4 class="font-bold">Manual Verification Required</h4>
                                    <p class="text-xs mt-1 text-amber-700">${data.message}</p>
                                </div>
                            </div>
                        </div>
                    `;
                }
            } catch (err) {
                console.error("Batch check error:", err);
                showToast("Server error during verification", "error");
            }
        });
    }
}

// Order & Sample Tracking Modal
function setupOrderTracker() {
    const btnOpen = document.getElementById("btn-open-track");
    const modal = document.getElementById("track-modal");
    const btnClose = document.getElementById("btn-close-track");
    const form = document.getElementById("track-form");
    const input = document.getElementById("track-input");
    const resultBox = document.getElementById("track-result");

    if (btnOpen && modal) {
        btnOpen.addEventListener("click", () => {
            modal.classList.add("active");
        });
    }
    if (btnClose && modal) {
        btnClose.addEventListener("click", () => {
            modal.classList.remove("active");
        });
    }

    if (form) {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const code = input.value.trim();
            if (!code) return;

            resultBox.innerHTML = `<p class="text-sm text-slate-500 text-center py-4"><i class="fas fa-spinner fa-spin mr-2"></i>Searching tracking record...</p>`;
            resultBox.classList.remove("hidden");

            try {
                const res = await fetch(`/api/orders/track/${encodeURIComponent(code)}`);
                const data = await res.json();

                if (data.status === "success" && data.order) {
                    const o = data.order;
                    const statusColor = o.status === "Delivered" ? "bg-emerald-600" : o.status === "Dispatched" ? "bg-sky-600" : "bg-amber-500";
                    resultBox.innerHTML = `
                        <div class="bg-slate-50 p-4 rounded-xl border border-slate-200 mt-3 text-sm">
                            <div class="flex justify-between items-center pb-3 border-b border-slate-200">
                                <div>
                                    <span class="text-xs text-slate-400 font-semibold">TRACKING ID</span>
                                    <p class="font-bold text-slate-900">${o.tracking_code}</p>
                                </div>
                                <span class="px-3 py-1 ${statusColor} text-white font-bold text-xs rounded-full uppercase">${o.status}</span>
                            </div>
                            <div class="py-3 space-y-1.5 text-xs text-slate-600">
                                <p><span class="font-semibold text-slate-700">Client:</span> ${o.customer_name} ${o.organization ? `(${o.organization})` : ''}</p>
                                <p><span class="font-semibold text-slate-700">Product:</span> ${o.product_name} (${o.variant}) x ${o.quantity} units</p>
                                <p><span class="font-semibold text-slate-700">Type:</span> ${o.order_type}</p>
                                <p><span class="font-semibold text-slate-700">Destination:</span> ${o.city}, ${o.state} - ${o.pincode}</p>
                                <p><span class="font-semibold text-slate-700">Created:</span> ${o.created_at}</p>
                            </div>
                        </div>
                    `;
                } else {
                    resultBox.innerHTML = `<p class="text-sm text-rose-600 text-center py-3">No record found. Please verify your Tracking ID (e.g. SMP-849201) or Registered Phone Number.</p>`;
                }
            } catch (err) {
                resultBox.innerHTML = `<p class="text-sm text-rose-600 text-center py-3">No record found or server error.</p>`;
            }
        });
    }
}

// Free Sample & Order Modal Logic
function setupSampleModal() {
    const modal = document.getElementById("sample-modal");
    const openBtns = document.querySelectorAll(".btn-open-sample");
    const closeBtn = document.getElementById("btn-close-sample");
    const form = document.getElementById("sample-order-form");

    openBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            if (modal) modal.classList.add("active");
        });
    });

    if (closeBtn && modal) {
        closeBtn.addEventListener("click", () => {
            modal.classList.remove("active");
        });
    }

    if (form) {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const submitBtn = form.querySelector("button[type='submit']");
            submitBtn.disabled = true;
            submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin mr-2"></i>Processing Request...`;

            const orderType = document.getElementById("form-order-type").value;
            const fullProdSelection = document.getElementById("sample-product").value;
            const [prodName, variantWeight] = fullProdSelection.split(" - ");

            const payload = {
                customer_name: document.getElementById("form-name").value.trim(),
                organization: document.getElementById("form-org").value.trim(),
                organization_type: document.getElementById("form-org-type").value,
                email: document.getElementById("form-email").value.trim(),
                phone: document.getElementById("form-phone").value.trim(),
                product_name: prodName || "Bpair Absorbent Cotton Roll (Standard)",
                variant: variantWeight || "500g",
                quantity: parseInt(document.getElementById("form-qty").value) || 1,
                order_type: orderType,
                shipping_address: document.getElementById("form-address").value.trim(),
                city: document.getElementById("form-city").value.trim(),
                state: document.getElementById("form-state").value.trim(),
                pincode: document.getElementById("form-pin").value.trim(),
                notes: document.getElementById("form-notes").value.trim()
            };

            try {
                const res = await fetch("/api/orders", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();

                if (data.status === "success") {
                    form.reset();
                    if (modal) modal.classList.remove("active");
                    showToast(`Request submitted! Your Tracking ID is: ${data.tracking_code}`, "success");
                    
                    // Show confirmation alert
                    setTimeout(() => {
                        alert(`Thank you! Your ${orderType} request has been logged.\nTracking Code: ${data.tracking_code}\nOur Kolhapur fulfillment team will dispatch your sample package promptly.`);
                    }, 500);
                } else {
                    showToast("Failed to place request. Please check details.", "error");
                }
            } catch (err) {
                console.error("Order submission failed:", err);
                showToast("Network error. Please try again.", "error");
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = `Submit Official Request <i class="fas fa-paper-plane ml-2"></i>`;
            }
        });
    }
}

// B2B Contact / Inquiry Form
function setupInquiryForm() {
    const form = document.getElementById("b2b-inquiry-form");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const submitBtn = form.querySelector("button[type='submit']");
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin mr-2"></i>Sending Inquiry...`;

        const payload = {
            name: document.getElementById("inq-name").value.trim(),
            email: document.getElementById("inq-email").value.trim(),
            phone: document.getElementById("inq-phone").value.trim(),
            organization: document.getElementById("inq-org").value.trim(),
            interest_type: document.getElementById("inq-interest").value,
            subject: document.getElementById("inq-subject").value.trim(),
            message: document.getElementById("inq-message").value.trim()
        };

        try {
            const res = await fetch("/api/inquiries", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();

            if (data.status === "success") {
                form.reset();
                showToast("Inquiry received! Our sales division will contact you shortly.", "success");
            } else {
                showToast("Could not send inquiry. Please try again.", "error");
            }
        } catch (err) {
            console.error("Inquiry error:", err);
            showToast("Network error. Please try again.", "error");
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = `Send Message to Sales Division <i class="fas fa-arrow-right ml-2"></i>`;
        }
    });
}

// ML Smart Product & Needle Gauge Advisor
let lastMLRecommendation = null;

function setupMLAdvisor() {
    const form = document.getElementById("ml-advisor-form");
    const applyBtn = document.getElementById("btn-apply-ml-quote");
    if (!form) return;

    const runRecommendation = async () => {
        const payload = {
            use_case: document.getElementById("ml-use-case").value,
            buyer_type: document.getElementById("ml-buyer-type").value,
            monthly_units: parseInt(document.getElementById("ml-monthly-units").value) || 2000,
            priority: document.getElementById("ml-priority").value
        };

        try {
            const res = await fetch("/api/ml/recommend", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (data.status === "success" && data.recommendation) {
                const r = data.recommendation;
                lastMLRecommendation = r;
                document.getElementById("ml-rec-name").textContent = r.product_name;
                document.getElementById("ml-rec-variant").textContent = r.variant;
                document.getElementById("ml-rec-confidence").textContent = `${r.confidence_pct}% ML Match`;
                document.getElementById("ml-rec-gauge").textContent = r.needle_gauge;
                document.getElementById("ml-rec-luer").textContent = r.luer_type;
                document.getElementById("ml-rec-price").textContent = `₹${Number(r.unit_price).toFixed(2)} / unit`;
                document.getElementById("ml-rec-pack").textContent = r.pack_info;
                document.getElementById("ml-rec-rationale").textContent = r.rationale;
            }
        } catch (err) {
            console.error("ML recommendation error:", err);
        }
    };

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        await runRecommendation();
        showToast("ML Advisor updated your optimal product & gauge!", "success");
    });

    if (applyBtn) {
        applyBtn.addEventListener("click", () => {
            if (!lastMLRecommendation) return;
            const calcSelect = document.getElementById("calc-product");
            const qtyInput = document.getElementById("calc-qty");
            if (calcSelect && productsData.length > 0) {
                for (let pIdx = 0; pIdx < productsData.length; pIdx++) {
                    if (productsData[pIdx].name === lastMLRecommendation.product_name) {
                        const vIdx = productsData[pIdx].variants.findIndex(v => v.weight === lastMLRecommendation.variant);
                        calcSelect.value = `${pIdx}-${vIdx >= 0 ? vIdx : 0}`;
                        break;
                    }
                }
            }
            if (qtyInput) qtyInput.value = lastMLRecommendation.recommended_qty;
            calculateInstantQuote();
            showToast(`Loaded ${lastMLRecommendation.product_name} into Bulk Calculator!`, "info");
        });
    }

    runRecommendation();
}
