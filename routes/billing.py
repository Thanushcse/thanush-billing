from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from models.db import connect, log_activity
from models.invoice import generate_invoice_html
from datetime import datetime
from functools import wraps

billing = Blueprint("billing", __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

@billing.route("/")
@login_required
def new_bill():
    import ast
    conn = connect()
    customers = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    products = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    low_stock = conn.execute(
        "SELECT * FROM products WHERE stock < 5 ORDER BY stock ASC"
    ).fetchall()

    # Prefill from website order
    prefill = None
    if "web_order_prefill" in session:
        prefill = session.pop("web_order_prefill")
        print("PREFILL DATA:",prefill)
    else:
        print("NO PREFILL IN SESSION")    

    conn.close()
    return render_template("billing.html",
                           customers=customers,
                           products=products,
                           low_stock=low_stock,
                           prefill=prefill)

@billing.route("/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()
    bill_date = data.get("bill_date", "")
    if bill_date:
        try:
            from datetime import datetime as dt
            bill_date = dt.strptime(bill_date, "%Y-%m-%d").strftime("%d-%m-%Y")
        except:
            bill_date = datetime.now().strftime("%d-%m-%Y")
    else:
        bill_date = datetime.now().strftime("%d-%m-%Y")

    invoice_no = ("EST-" if data["bill_type"] == "Estimate" else "INV-") + \
                 datetime.now().strftime("%Y%m%d%H%M%S")
    items = data["items"]
    subtotal = sum(item["amount"] for item in items)
    taxable = round(subtotal / 1.18, 2)
    cgst = round(taxable * 0.09, 2)
    sgst = round(taxable * 0.09, 2)
    total = round(subtotal, 2)
    paid = float(data.get("paid", 0))
    balance = round(total - paid, 2)

    invoice_data = {
        "invoice_no": invoice_no,
        "customer": data["customer"],
        "phone": data["phone"],
        "address": data.get("address", ""),
        "customer_gst": data.get("customer_gst", ""),
        "date": bill_date,
        "items": items,
        "taxable": taxable,
        "cgst": cgst,
        "sgst": sgst,
        "total": total,
        "paid": paid,
        "balance": balance,
        "bill_type": data["bill_type"],
        "notes": data.get("notes", ""),
    }

    html = generate_invoice_html(invoice_data)

    conn = connect()
    conn.execute(
        """INSERT INTO invoices(invoice_no,customer,phone,address,customer_gst,
        items,taxable,cgst,sgst,total,paid,balance,date,html,bill_type,notes,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (invoice_no, invoice_data["customer"], invoice_data["phone"],
         invoice_data["address"], invoice_data["customer_gst"],
         str(items), taxable, cgst, sgst, total, paid, balance,
         invoice_data["date"], html, invoice_data["bill_type"],
         invoice_data["notes"], session["user"])
    )

    # Update stock
    for item in items:
        conn.execute(
            "UPDATE products SET stock = stock - ? WHERE name=?",
            (item["qty"], item["name"])
        )
    conn.commit()
    if balance > 0:
        conn.execute(
            """INSERT INTO pending_payments
            (invoice_no,customer,phone,total,paid,balance,date,due_date,notes,status,created_by)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (invoice_no, invoice_data["customer"], invoice_data["phone"],
            total, paid, balance, invoice_data["date"], "",
            f"Bill: {invoice_no}", "pending", session["user"])
        )
        conn.commit()
    conn.close()

    log_activity(session["user"], "BILL GENERATED", f"{invoice_no} | {invoice_data['customer']} | ₹{total}")

    return jsonify({"success": True, "invoice_no": invoice_no, "html": html})

@billing.route("/get_product/<name>")
@login_required
def get_product(n):
    conn = connect()
    product = conn.execute(
        "SELECT * FROM products WHERE name=?", (n,)
    ).fetchone()
    conn.close()
    if product:
        return jsonify({
            "name": product["name"],
            "hsn": product["hsn"],
            "price": product["price"],
            "stock": product["stock"],
            "unit": product["unit"] or "Nos"
        })
    return jsonify({"error": "Not found"}), 404