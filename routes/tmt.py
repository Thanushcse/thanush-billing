from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify, flash
from models.db import connect, log_activity
from models.invoice import generate_tmt_invoice_html
from datetime import datetime
from functools import wraps

tmt = Blueprint("tmt", __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        if session.get("role") != "admin":
            flash("Admin access required!", "danger")
            return redirect(url_for("main.dashboard"))
        return f(*args, **kwargs)
    return decorated

TMT_STD_WEIGHT = {
    "6mm": 2.67, "8mm": 4.74, "10mm": 7.40,
    "12mm": 10.67, "16mm": 18.96, "20mm": 29.62, "25mm": 46.20
}

@tmt.route("/tmt")
@login_required
def tmt_bill():
    prefill = None
    if "web_order_prefill" in session:
        prefill = session.pop("web_order_prefill")
        if prefill and "items" in prefill:
            prefill["items"] = list(prefill["items"])
    conn = connect()
    customers = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    brands_raw = conn.execute("SELECT * FROM tmt_brands ORDER BY brand, mm").fetchall()
    conn.close()

    brands = {}
    for b in brands_raw:
        if b["brand"] not in brands:
            brands[b["brand"]] = []
        brands[b["brand"]].append(dict(b))

    return render_template("tmt.html",
                           customers=customers,
                           brands=brands,
                           std_weights=TMT_STD_WEIGHT,
                           prefill=prefill)

@tmt.route("/tmt/generate", methods=["POST"])
@login_required
def tmt_generate():
    data = request.get_json()
    bill_date = data.get("bill_date", "")
    if bill_date:
        from datetime import datetime as dt
        try:
            bill_date = dt.strptime(bill_date, "%Y-%m-%d").strftime("%d-%m-%Y")
        except:
            bill_date = datetime.now().strftime("%d-%m-%Y")
    else:
        bill_date = datetime.now().strftime("%d-%m-%Y")
    invoice_no = "TMT-" + datetime.now().strftime("%Y%m%d%H%M%S")

    items = data["items"]
    grand_weight = round(sum(i.get("total_weight", 0) for i in items), 2)
    grand_total = round(sum(i["amount"] for i in items), 2)
    taxable = round(grand_total / 1.18, 2)
    cgst = round(taxable * 0.09, 2)
    sgst = round(taxable * 0.09, 2)
    paid = float(data.get("paid", 0))
    balance = round(grand_total - paid, 2)

    tmt_data = {
        "invoice_no": invoice_no,
        "customer": data["customer"],
        "phone": data["phone"],
        "address": data.get("address", ""),
        "customer_gst": data.get("customer_gst", ""),
        "date":bill_date,    
        "items": items,
        "grand_weight": grand_weight,
        "taxable": taxable, "cgst": cgst, "sgst": sgst,
        "total": grand_total, "paid": paid, "balance": balance,
        "notes": data.get("notes", ""),
    }

    html = generate_tmt_invoice_html(tmt_data)

    conn = connect()
    conn.execute(
        """INSERT INTO invoices(invoice_no,customer,phone,address,customer_gst,
        items,taxable,cgst,sgst,total,paid,balance,date,html,bill_type,notes,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (invoice_no, tmt_data["customer"], tmt_data["phone"],
         tmt_data["address"], tmt_data["customer_gst"],
         str(items), taxable, cgst, sgst, grand_total, paid, balance,
         tmt_data["date"], html, "TMT Invoice", tmt_data["notes"], session["user"])
    )

    # Auto pending if balance > 0
    if balance > 0:
        conn.execute(
            """INSERT INTO pending_payments
            (invoice_no,customer,phone,total,paid,balance,date,due_date,notes,status,created_by)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (invoice_no, tmt_data["customer"], tmt_data["phone"],
             grand_total, paid, balance, tmt_data["date"], "",
             f"TMT Bill: {invoice_no}", "pending", session["user"])
        )

    conn.commit()
    conn.close()

    log_activity(session["user"], "TMT BILL",
                 f"{invoice_no} | {tmt_data['customer']} | ₹{grand_total}")
    return jsonify({"success": True, "invoice_no": invoice_no, "html": html})

# ===================== BRAND MANAGEMENT =====================
@tmt.route("/tmt/brands")
@login_required
def tmt_brands():
    conn = connect()
    brands = conn.execute("SELECT * FROM tmt_brands ORDER BY brand, mm").fetchall()
    history = conn.execute(
        "SELECT * FROM tmt_price_history ORDER BY id DESC LIMIT 30"
    ).fetchall()
    conn.close()
    return render_template("tmt_brands.html", brands=brands, history=history,
                           std_weights=TMT_STD_WEIGHT)

@tmt.route("/tmt/brands/add", methods=["POST"])
@admin_required
def add_tmt_brand():
    brand = request.form.get("brand", "").strip()
    mm = request.form.get("mm", "").strip()
    rate_type = request.form.get("rate_type", "weight_based")
    rate = float(request.form.get("rate", 0))
    hsn = request.form.get("hsn", "72141000").strip()

    if not brand or not mm:
        flash("Brand and MM required!", "danger")
        return redirect(url_for("tmt.tmt_brands"))

    conn = connect()
    existing = conn.execute(
        "SELECT * FROM tmt_brands WHERE brand=? AND mm=?", (brand, mm)
    ).fetchone()

    if existing:
        flash(f"{brand} {mm} already exists!", "warning")
    else:
        conn.execute(
            "INSERT INTO tmt_brands(brand,mm,rate_type,rate,hsn,updated_at) VALUES(?,?,?,?,?,?)",
            (brand, mm, rate_type, rate, hsn,
             datetime.now().strftime("%d-%m-%Y %H:%M"))
        )
        conn.commit()
        log_activity(session["user"], "ADD TMT BRAND",
                     f"{brand} {mm} @ ₹{rate} HSN:{hsn}")
        flash(f"✅ {brand} {mm} added!", "success")
    conn.close()
    return redirect(url_for("tmt.tmt_brands"))

@tmt.route("/tmt/brands/update_rate", methods=["POST"])
@login_required
def update_tmt_rate():
    bid = int(request.form.get("id"))
    new_rate = float(request.form.get("rate", 0))

    conn = connect()
    brand_row = conn.execute(
        "SELECT * FROM tmt_brands WHERE id=?", (bid,)
    ).fetchone()

    if brand_row:
        old_rate = brand_row["rate"]
        conn.execute(
            "UPDATE tmt_brands SET rate=?, updated_at=? WHERE id=?",
            (new_rate, datetime.now().strftime("%d-%m-%Y %H:%M"), bid)
        )
        conn.execute(
            """INSERT INTO tmt_price_history(brand,mm,old_rate,new_rate,rate_type,changed_by,changed_at)
            VALUES(?,?,?,?,?,?,?)""",
            (brand_row["brand"], brand_row["mm"], old_rate, new_rate,
             brand_row["rate_type"], session["user"],
             datetime.now().strftime("%d-%m-%Y %H:%M"))
        )
        conn.commit()
        log_activity(session["user"], "UPDATE TMT RATE",
                     f"{brand_row['brand']} {brand_row['mm']}: ₹{old_rate} → ₹{new_rate}")
        flash(f"✅ {brand_row['brand']} {brand_row['mm']} updated to ₹{new_rate}!", "success")
    conn.close()
    return redirect(url_for("tmt.tmt_brands"))

@tmt.route("/tmt/brands/bulk_update", methods=["POST"])
@login_required
def bulk_update_rates():
    brand = request.form.get("brand")
    new_rate = float(request.form.get("bulk_rate", 0))

    conn = connect()
    rows = conn.execute(
        "SELECT * FROM tmt_brands WHERE brand=?", (brand,)
    ).fetchall()

    for row in rows:
        old_rate = row["rate"]
        conn.execute(
            "UPDATE tmt_brands SET rate=?, updated_at=? WHERE id=?",
            (new_rate, datetime.now().strftime("%d-%m-%Y %H:%M"), row["id"])
        )
        conn.execute(
            """INSERT INTO tmt_price_history(brand,mm,old_rate,new_rate,rate_type,changed_by,changed_at)
            VALUES(?,?,?,?,?,?,?)""",
            (brand, row["mm"], old_rate, new_rate, row["rate_type"],
             session["user"], datetime.now().strftime("%d-%m-%Y %H:%M"))
        )

    conn.commit()
    conn.close()
    log_activity(session["user"], "BULK UPDATE", f"{brand} all MM → ₹{new_rate}")
    flash(f"✅ All {brand} rates updated to ₹{new_rate}!", "success")
    return redirect(url_for("tmt.tmt_brands"))

@tmt.route("/tmt/brands/delete/<int:bid>")
@admin_required
def delete_tmt_brand(bid):
    conn = connect()
    conn.execute("DELETE FROM tmt_brands WHERE id=?", (bid,))
    conn.commit()
    conn.close()
    flash("Brand deleted!", "warning")
    return redirect(url_for("tmt.tmt_brands"))

@tmt.route("/api/tmt_brands")
@login_required
def api_tmt_brands():
    conn = connect()
    brands = conn.execute("SELECT * FROM tmt_brands ORDER BY brand, mm").fetchall()
    conn.close()
    return jsonify([dict(b) for b in brands])