// Sammaynay Pharma - Admin Portal Logic

document.addEventListener("DOMContentLoaded", () => {
    loadDashboardStats();
    loadMLForecast();
    loadOrders();
    loadInquiries();
    setupBatchModal();
});

async function loadDashboardStats() {
    try {
        const res = await fetch("/api/admin/stats");
        const data = await res.json();
        
        document.getElementById("stat-orders").textContent = data.total_orders;
        document.getElementById("stat-revenue").textContent = `₹${data.total_order_value.toLocaleString('en-IN')}`;
        document.getElementById("stat-samples").textContent = data.sample_requests;
        document.getElementById("stat-inquiries").textContent = data.pending_inquiries;
        document.getElementById("stat-batches").textContent = data.verified_batches;
    } catch (err) {
        console.error("Failed to load stats:", err);
    }
}

async function loadOrders() {
    const tableBody = document.getElementById("orders-table-body");
    if (!tableBody) return;

    try {
        const res = await fetch("/api/admin/orders");
        const data = await res.json();

        if (data.status === "success" && data.orders.length > 0) {
            tableBody.innerHTML = data.orders.map(o => {
                const statusBadge = 
                    o.status === "Delivered" ? "bg-emerald-100 text-emerald-800" :
                    o.status === "Dispatched" ? "bg-sky-100 text-sky-800" :
                    o.status === "Processing" ? "bg-indigo-100 text-indigo-800" :
                    "bg-amber-100 text-amber-800";

                return `
                    <tr class="hover:bg-slate-50 transition border-b border-slate-100 text-sm">
                        <td class="px-6 py-4 font-mono font-bold text-slate-800">${o.tracking_code}</td>
                        <td class="px-6 py-4">
                            <div class="font-semibold text-slate-900">${o.customer_name}</div>
                            <div class="text-xs text-slate-500">${o.organization || 'Individual'} (${o.phone})</div>
                        </td>
                        <td class="px-6 py-4">
                            <div class="font-medium text-slate-800">${o.product_name}</div>
                            <div class="text-xs text-slate-500">${o.variant} • ${o.quantity} units (${o.order_type})</div>
                        </td>
                        <td class="px-6 py-4 text-xs text-slate-600">
                            ${o.city}, ${o.state} - ${o.pincode}
                        </td>
                        <td class="px-6 py-4 font-bold text-slate-900">
                            ${o.estimated_amount > 0 ? `₹${o.estimated_amount.toLocaleString('en-IN')}` : '<span class="text-emerald-600 font-normal">Free Sample</span>'}
                        </td>
                        <td class="px-6 py-4">
                            <select onchange="updateOrderStatus(${o.id}, this.value)" class="text-xs font-semibold rounded-lg px-2.5 py-1.5 border border-slate-200 ${statusBadge} focus:outline-none">
                                <option value="Pending" ${o.status === 'Pending' ? 'selected' : ''}>Pending</option>
                                <option value="Processing" ${o.status === 'Processing' ? 'selected' : ''}>Processing</option>
                                <option value="Dispatched" ${o.status === 'Dispatched' ? 'selected' : ''}>Dispatched</option>
                                <option value="Delivered" ${o.status === 'Delivered' ? 'selected' : ''}>Delivered</option>
                                <option value="Cancelled" ${o.status === 'Cancelled' ? 'selected' : ''}>Cancelled</option>
                            </select>
                        </td>
                    </tr>
                `;
            }).join("");
        } else {
            tableBody.innerHTML = `<tr><td colspan="6" class="text-center py-6 text-slate-400">No orders or sample requests found.</td></tr>`;
        }
    } catch (err) {
        console.error("Error loading orders:", err);
    }
}

async function updateOrderStatus(orderId, newStatus) {
    try {
        const res = await fetch(`/api/admin/orders/${orderId}/status`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ status: newStatus })
        });
        const data = await res.json();
        if (data.status === "success") {
            loadDashboardStats();
        }
    } catch (err) {
        alert("Failed to update status");
    }
}

async function loadInquiries() {
    const tableBody = document.getElementById("inquiries-table-body");
    if (!tableBody) return;

    try {
        const res = await fetch("/api/admin/inquiries");
        const data = await res.json();

        if (data.status === "success" && data.inquiries.length > 0) {
            tableBody.innerHTML = data.inquiries.map(inq => {
                const ml = inq.ml_lead || { priority: "Standard", confidence_pct: 50, recommended_action: "Standard follow-up" };
                const mlBadge =
                    ml.priority === "High" ? "bg-rose-100 text-rose-800 border-rose-200" :
                    ml.priority === "Medium" ? "bg-amber-100 text-amber-800 border-amber-200" :
                    "bg-slate-100 text-slate-700 border-slate-200";

                return `
                <tr class="hover:bg-slate-50 transition border-b border-slate-100 text-sm">
                    <td class="px-6 py-4">
                        <div class="font-semibold text-slate-900">${inq.name}</div>
                        <div class="text-xs text-slate-500">${inq.email} | ${inq.phone}</div>
                    </td>
                    <td class="px-6 py-4">
                        <span class="px-2.5 py-1 rounded-full text-xs font-bold border ${mlBadge}">
                            ${ml.priority} (${ml.confidence_pct}%)
                        </span>
                        <div class="text-[11px] text-slate-500 mt-1">${ml.recommended_action}</div>
                    </td>
                    <td class="px-6 py-4">
                        <span class="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            ${inq.interest_type || 'General'}
                        </span>
                        <div class="text-xs text-slate-500 mt-1">${inq.organization || 'Private'}</div>
                    </td>
                    <td class="px-6 py-4">
                        <div class="font-medium text-slate-900">${inq.subject}</div>
                        <p class="text-xs text-slate-600 line-clamp-2 mt-0.5">${inq.message}</p>
                    </td>
                    <td class="px-6 py-4 text-xs text-slate-500 whitespace-nowrap">
                        ${inq.created_at}
                    </td>
                    <td class="px-6 py-4 text-right">
                        <a href="mailto:${inq.email}?subject=Re: Sammaynay Pharma Inquiry - ${encodeURIComponent(inq.subject)}" class="text-xs font-semibold px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 hover:bg-emerald-600 hover:text-white transition">
                            <i class="fas fa-reply mr-1"></i> Reply
                        </a>
                    </td>
                </tr>
            `;
            }).join("");
        } else {
            tableBody.innerHTML = `<tr><td colspan="6" class="text-center py-6 text-slate-400">No incoming inquiries found.</td></tr>`;
        }
    } catch (err) {
        console.error("Error loading inquiries:", err);
    }
}

async function loadMLForecast() {
    const grid = document.getElementById("ml-forecast-grid");
    if (!grid) return;

    try {
        const res = await fetch("/api/ml/forecast");
        const data = await res.json();
        if (data.status === "success" && data.forecasts) {
            grid.innerHTML = data.forecasts.map(f => {
                const badgeClass = f.growth_pct >= 12
                    ? "bg-amber-100 text-amber-800"
                    : "bg-emerald-100 text-emerald-800";
                return `
                    <div class="p-4 rounded-xl border border-slate-200 bg-slate-50/60 space-y-2">
                        <div class="text-xs font-bold text-slate-800 line-clamp-1" title="${f.sku}">${f.sku}</div>
                        <div class="flex items-baseline justify-between">
                            <span class="text-xl font-extrabold text-indigo-700">${f.predicted_next_30d_units.toLocaleString('en-IN')}</span>
                            <span class="text-[11px] font-bold px-2 py-0.5 rounded-full ${badgeClass}">+${f.growth_pct}%</span>
                        </div>
                        <div class="text-[11px] text-slate-500">Current: ${f.current_month_units.toLocaleString('en-IN')} units</div>
                        <div class="text-[11px] font-semibold text-indigo-700 pt-1 border-t border-slate-200">
                            <i class="fas fa-industry mr-1"></i> ${f.stock_recommendation}
                        </div>
                    </div>
                `;
            }).join("");
        }
    } catch (err) {
        console.error("Failed to load ML forecast:", err);
    }
}

function setupBatchModal() {
    const modal = document.getElementById("batch-modal");
    const openBtn = document.getElementById("btn-open-batch-modal");
    const closeBtn = document.getElementById("btn-close-batch-modal");
    const form = document.getElementById("create-batch-form");

    if (openBtn && modal) openBtn.onclick = () => modal.classList.add("active");
    if (closeBtn && modal) closeBtn.onclick = () => modal.classList.remove("active");

    if (form) {
        form.onsubmit = async (e) => {
            e.preventDefault();
            const payload = {
                batch_no: document.getElementById("b-no").value.trim(),
                product_name: document.getElementById("b-product").value.trim(),
                net_weight: document.getElementById("b-weight").value.trim(),
                mfg_date: document.getElementById("b-mfg").value.trim(),
                exp_date: document.getElementById("b-exp").value.trim(),
                mrp: document.getElementById("b-mrp").value.trim(),
                qc_status: document.getElementById("b-qc").value,
                purity_rating: document.getElementById("b-purity").value.trim(),
                absorbency_test: document.getElementById("b-absorb").value.trim(),
                chlorine_content: document.getElementById("b-chlorine").value.trim(),
                inspector_remarks: document.getElementById("b-remarks").value.trim()
            };

            try {
                const res = await fetch("/api/admin/batches", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.status === "success") {
                    alert("Batch registered successfully into Central QA registry!");
                    form.reset();
                    if (modal) modal.classList.remove("active");
                    loadDashboardStats();
                }
            } catch (err) {
                alert("Failed to register batch");
            }
        };
    }
}
