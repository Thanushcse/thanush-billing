from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify, send_file
from models.db import connect, log_activity
from models.encryption import hash_password
from datetime import datetime
from functools import wraps
import io

main = Blueprint("main", __name__)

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

# ===================== DASHBOARD =====================
@main.route("/dashboard")
@login_required
def dashboard():
    conn = connect()
    today = datetime.now().strftime("%d-%m-%Y")

    today_invoices = conn.execute(
        "SELECT * FROM invoices WHERE date=?", (today,)
    ).fetchall()
    today_total = sum(inv["total"] for inv in today_invoices)
    today_count = len(today_invoices)

    all_invoices = conn.execute("SELECT * FROM invoices").fetchall()
    total_revenue = sum(inv["total"] for inv in all_invoices)
    total_pending = sum(inv["balance"] for inv in all_invoices)

    low_stock = conn.execute(
        "SELECT * FROM products WHERE stock < 5 ORDER BY stock ASC"
    ).fetchall()

    recent = conn.execute(
        "SELECT * FROM invoices ORDER BY id DESC LIMIT 10"
    ).fetchall()

    # Monthly sales (last 6 months)
    monthly = conn.execute("""
        SELECT substr(date, 4, 7) as month, SUM(total) as total
        FROM invoices
        GROUP BY month
        ORDER BY month DESC
        LIMIT 6
    """).fetchall()

    # Website orders
    import ast as _ast
    try:
        raw_orders = conn.execute(
            "SELECT * FROM orders WHERE status='pending' ORDER BY id DESC"
        ).fetchall()
        website_orders = []
        for o in raw_orders:
            o_dict = dict(o)
            try:
                o_dict['items_list'] = _ast.literal_eval(o['items'])
            except:
                o_dict['items_list'] = []
            website_orders.append(o_dict)
        pending_web = len(website_orders)
    except:
        website_orders = []
        pending_web = 0

    conn.close()

    return render_template("dashboard.html",
        today_total=today_total,
        today_count=today_count,
        total_revenue=total_revenue,
        total_pending=total_pending,
        low_stock=low_stock,
        recent=recent,
        monthly=monthly,
        website_orders=website_orders,
        pending_web=pending_web
    )

# ===================== PRODUCTS =====================
@main.route("/products")
@login_required
def products():
    conn = connect()
    products = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    conn.close()
    return render_template("products.html", products=products)

@main.route("/products/add", methods=["POST"])
@login_required
def add_product():
    name = request.form.get("name", "").strip()
    hsn = request.form.get("hsn", "").strip()
    price = float(request.form.get("price", 0))
    stock = int(request.form.get("stock", 0))
    unit = request.form.get("unit", "Nos")
    category = request.form.get("category", "General").strip()
    image_url = request.form.get("image_url", "").strip()

    if not name or not hsn:
        flash("Name and HSN required!", "danger")
        return redirect(url_for("main.products"))

    conn = connect()
    conn.execute(
        "INSERT INTO products(name,hsn,price,stock,unit,category,image_url) VALUES(?,?,?,?,?,?,?)",
        (name, hsn, price, stock, unit, category, image_url)
    )
    conn.commit()
    conn.close()
    log_activity(session["user"], "ADD PRODUCT", name)
    flash(f"Product '{name}' added!", "success")
    return redirect(url_for("main.products"))

@main.route("/products/edit/<int:pid>", methods=["POST"])
@login_required
def edit_product(pid):
    price = float(request.form.get("price", 0))
    stock = int(request.form.get("stock", 0))
    unit = request.form.get("unit", "Nos")
    conn = connect()
    conn.execute(
        "UPDATE products SET price=?, stock=?, unit=? WHERE id=?",
        (price, stock, unit, pid)
    )
    conn.commit()
    conn.close()
    flash("Product updated!", "success")
    return redirect(url_for("main.products"))

@main.route("/products/delete/<int:pid>")
@admin_required
def delete_product(pid):
    conn = connect()
    conn.execute("DELETE FROM products WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    flash("Product deleted!", "warning")
    return redirect(url_for("main.products"))

# ===================== CUSTOMERS =====================
@main.route("/customers")
@login_required
def customers():
    conn = connect()
    customers = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    conn.close()
    return render_template("customers.html", customers=customers)

@main.route("/customers/add", methods=["POST"])
@login_required
def add_customer():
    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    gst_no = request.form.get("gst_no", "").strip()

    if not name or not phone:
        flash("Name and Phone required!", "danger")
        return redirect(url_for("main.customers"))

    conn = connect()
    conn.execute(
        "INSERT INTO customers(name,phone,address,gst_no) VALUES(?,?,?,?)",
        (name, phone, address, gst_no)
    )
    conn.commit()
    conn.close()
    log_activity(session["user"], "ADD CUSTOMER", name)
    flash(f"Customer '{name}' added!", "success")
    return redirect(url_for("main.customers"))

@main.route("/customers/delete/<int:cid>")
@admin_required
def delete_customer(cid):
    conn = connect()
    conn.execute("DELETE FROM customers WHERE id=?", (cid,))
    conn.commit()
    conn.close()
    flash("Customer deleted!", "warning")
    return redirect(url_for("main.customers"))

@main.route("/customers/get/<int:cid>")
@login_required
def get_customer(cid):
    conn = connect()
    c = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    conn.close()
    if c:
        return jsonify(dict(c))
    return jsonify({}), 404
@main.route("/products/toggle_show_price/<int:pid>")
@login_required
def toggle_show_price(pid):
    conn = connect()
    p = conn.execute("SELECT show_price FROM products WHERE id=?", (pid,)).fetchone()
    if p:
        conn.execute("UPDATE products SET show_price=? WHERE id=?",
                     (0 if p["show_price"] else 1, pid))
        conn.commit()
    conn.close()
    return redirect(url_for("main.products"))

@main.route("/products/toggle_featured/<int:pid>")
@login_required
def toggle_featured(pid):
    conn = connect()
    p = conn.execute("SELECT featured FROM products WHERE id=?", (pid,)).fetchone()
    if p:
        conn.execute("UPDATE products SET featured=? WHERE id=?",
                     (0 if p["featured"] else 1, pid))
        conn.commit()
    conn.close()
    return redirect(url_for("main.products"))

@main.route("/products/update_image/<int:pid>", methods=["POST"])
@login_required
def update_image(pid):
    image_url = request.form.get("image_url", "").strip()
    conn = connect()
    conn.execute("UPDATE products SET image_url=? WHERE id=?", (image_url, pid))
    conn.commit()
    conn.close()
    flash("✅ Image updated!", "success")
    return redirect(url_for("main.products"))

# ===================== INVOICE HISTORY =====================
@main.route("/invoices")
@login_required
def invoices():
    conn = connect()
    search = request.args.get("search", "")
    bill_type = request.args.get("type", "")

    query = "SELECT * FROM invoices WHERE 1=1"
    params = []

    if search:
        query += " AND (customer LIKE ? OR invoice_no LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if bill_type:
        query += " AND bill_type=?"
        params.append(bill_type)

    query += " ORDER BY id DESC"
    invoices = conn.execute(query, params).fetchall()
    conn.close()
    return render_template("invoices.html", invoices=invoices, search=search, bill_type=bill_type)

@main.route("/invoices/view/<int:inv_id>")
@login_required
def view_invoice(inv_id):
    conn = connect()
    inv = conn.execute("SELECT * FROM invoices WHERE id=?", (inv_id,)).fetchone()
    conn.close()
    if inv:
        return inv["html"], 200, {"Content-Type": "text/html"}
    flash("Invoice not found!", "danger")
    return redirect(url_for("main.invoices"))

@main.route("/invoices/delete/<int:inv_id>")
@admin_required
def delete_invoice(inv_id):
    conn = connect()
    conn.execute("DELETE FROM invoices WHERE id=?", (inv_id,))
    conn.commit()
    conn.close()
    flash("Invoice deleted!", "warning")
    return redirect(url_for("main.invoices"))

@main.route("/invoices/whatsapp/<int:inv_id>")
@login_required
def whatsapp_share(inv_id):
    conn = connect()
    inv = conn.execute("SELECT * FROM invoices WHERE id=?", (inv_id,)).fetchone()
    conn.close()
    if inv:
        msg = f"Dear {inv['customer']},\n\nYour invoice {inv['invoice_no']} for ₹{inv['total']} has been generated by Thanush Traders.\n\nDate: {inv['date']}\nBalance Due: ₹{inv['balance']}\n\nThank you for your business! 🙏"
        import urllib.parse
        wa_url = f"https://wa.me/{inv['phone']}?text={urllib.parse.quote(msg)}"
        return redirect(wa_url)
    return redirect(url_for("main.invoices"))

# ===================== REPORTS =====================
@main.route("/reports")
@login_required
def reports():
    conn = connect()

    month = request.args.get("month", datetime.now().strftime("%m"))
    year = request.args.get("year", datetime.now().strftime("%Y"))

    # Monthly invoices
    month_invoices = conn.execute("""
        SELECT * FROM invoices
        WHERE substr(date, 4, 2)=? AND substr(date, 7, 4)=?
        ORDER BY id DESC
    """, (month, year)).fetchall()

    month_total = sum(inv["total"] for inv in month_invoices)
    month_collected = sum(inv["paid"] for inv in month_invoices)
    month_pending = sum(inv["balance"] for inv in month_invoices)

    # Daily breakdown
    daily = conn.execute("""
        SELECT date, COUNT(*) as count, SUM(total) as total
        FROM invoices
        WHERE substr(date, 4, 2)=? AND substr(date, 7, 4)=?
        GROUP BY date ORDER BY date DESC
    """, (month, year)).fetchall()

    # Top customers
    top_customers = conn.execute("""
        SELECT customer, COUNT(*) as bills, SUM(total) as total
        FROM invoices
        GROUP BY customer ORDER BY total DESC LIMIT 10
    """).fetchall()

    conn.close()

    months = [
        ("01","January"),("02","February"),("03","March"),
        ("04","April"),("05","May"),("06","June"),
        ("07","July"),("08","August"),("09","September"),
        ("10","October"),("11","November"),("12","December")
    ]
    years = [str(y) for y in range(2024, 2030)]

    return render_template("reports.html",
        month_invoices=month_invoices,
        month_total=month_total,
        month_collected=month_collected,
        month_pending=month_pending,
        daily=daily,
        top_customers=top_customers,
        months=months,
        years=years,
        sel_month=month,
        sel_year=year
    )

# ===================== ADMIN - USER MANAGEMENT =====================
@main.route("/admin/users")
@admin_required
def admin_users():
    conn = connect()
    users = conn.execute("SELECT id, username, role, created_at FROM users").fetchall()
    logs = conn.execute(
        "SELECT * FROM activity_logs ORDER BY id DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return render_template("admin.html", users=users, logs=logs)

@main.route("/admin/users/add", methods=["POST"])
@admin_required
def add_user():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "staff")

    if not username or not password:
        flash("Username and Password required!", "danger")
        return redirect(url_for("main.admin_users"))

    conn = connect()
    try:
        conn.execute(
            "INSERT INTO users(username,password,role,created_at) VALUES(?,?,?,?)",
            (username, hash_password(password), role, datetime.now().strftime("%d-%m-%Y %H:%M"))
        )
        conn.commit()
        flash(f"User '{username}' created!", "success")
    except Exception as e:
        flash(f"Error: Username already exists!", "danger")
    conn.close()
    return redirect(url_for("main.admin_users"))

@main.route("/admin/users/delete/<int:uid>")
@admin_required
def delete_user(uid):
    conn = connect()
    user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if user and user["username"] == "admin":
        flash("Cannot delete admin!", "danger")
    else:
        conn.execute("DELETE FROM users WHERE id=?", (uid,))
        conn.commit()
        flash("User deleted!", "warning")
    conn.close()
    return redirect(url_for("main.admin_users"))

# ===================== API - Products search =====================
@main.route("/api/products")
@login_required
def api_products():
    search = request.args.get("q", "")
    conn = connect()
    products = conn.execute(
        "SELECT * FROM products WHERE name LIKE ? ORDER BY name",
        (f"%{search}%",)
    ).fetchall()
    conn.close()
    return jsonify([dict(p) for p in products])

@main.route("/api/low_stock")
@login_required
def api_low_stock():
    conn = connect()
    low = conn.execute(
        "SELECT name, stock, unit FROM products WHERE stock < 5"
    ).fetchall()
    conn.close()
    return jsonify([dict(p) for p in low])

# ===================== ORDER → BILL =====================
@main.route("/order_to_bill/<int:oid>")
@login_required
def order_to_bill(oid):
    conn = connect()
    order = conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    conn.close()

    if not order:
        flash("Order not found!", "danger")
        return redirect(url_for("main.dashboard"))

    # Parse items string safely
    import ast
    try:
        items = ast.literal_eval(order["items"])
    except:
        items = []

    # Auto detect — TMT or Regular
    is_tmt = all(item.get("type") == "tmt" for item in items) if items else False

    session["web_order_prefill"] = {
        "order_id": str(oid),
        "cust_name": order["customer_name"],
        "cust_phone": order["customer_phone"],
        "cust_address": order["customer_address"] or "",
        "items": items,
        "is_tmt": is_tmt
    }
    if is_tmt:
        return redirect(url_for("tmt.tmt_bill"))
    else:
        return redirect(url_for("billing.new_bill"))

@main.route("/mark_order_done/<int:oid>", methods=["POST"])
@login_required
def mark_order_done(oid):
    conn = connect()
    conn.execute("UPDATE orders SET status='completed' WHERE id=?", (oid,))
    conn.commit()
    conn.close()
    flash("✅ Order marked as completed!", "success")
    return redirect(url_for("main.dashboard"))