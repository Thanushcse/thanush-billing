from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from models.db import connect, log_activity
from datetime import datetime, timedelta
from functools import wraps
import urllib.parse

pending = Blueprint("pending", __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

# ===================== LIST =====================
@pending.route("/pending")
@login_required
def pending_list():
    conn = connect()
    search = request.args.get("search", "")

    if search:
        payments = conn.execute(
            """SELECT * FROM pending_payments
            WHERE status='pending' AND (customer LIKE ? OR phone LIKE ?)
            ORDER BY due_date ASC""",
            (f"%{search}%", f"%{search}%")
        ).fetchall()
    else:
        payments = conn.execute(
            """SELECT * FROM pending_payments
            WHERE status='pending'
            ORDER BY due_date ASC"""
        ).fetchall()

    # Summary
    total_pending = conn.execute(
        "SELECT SUM(balance) FROM pending_payments WHERE status='pending'"
    ).fetchone()[0] or 0

    total_customers = conn.execute(
        "SELECT COUNT(DISTINCT customer) FROM pending_payments WHERE status='pending'"
    ).fetchone()[0] or 0

    # Overdue count
    today = datetime.now().strftime("%Y-%m-%d")
    overdue_count = conn.execute(
        """SELECT COUNT(*) FROM pending_payments
        WHERE status='pending' AND due_date < ? AND due_date != ''""",
        (today,)
    ).fetchone()[0] or 0

    # Paid history
    paid_history = conn.execute(
        """SELECT * FROM pending_payments
        WHERE status='paid'
        ORDER BY id DESC LIMIT 20"""
    ).fetchall()

    conn.close()

    return render_template("pending.html",
                           payments=payments,
                           total_pending=total_pending,
                           total_customers=total_customers,
                           overdue_count=overdue_count,
                           paid_history=paid_history,
                           search=search,
                           today=today)

# ===================== ADD MANUALLY =====================
@pending.route("/pending/add", methods=["POST"])
@login_required
def add_pending():
    customer = request.form.get("customer", "").strip()
    phone = request.form.get("phone", "").strip()
    total = float(request.form.get("total", 0))
    paid = float(request.form.get("paid", 0))
    balance = round(total - paid, 2)
    due_date = request.form.get("due_date", "")
    notes = request.form.get("notes", "").strip()
    invoice_no = "MAN-" + datetime.now().strftime("%Y%m%d%H%M%S")

    if not customer:
        flash("Customer name required!", "danger")
        return redirect(url_for("pending.pending_list"))

    conn = connect()
    conn.execute(
        """INSERT INTO pending_payments
        (invoice_no,customer,phone,total,paid,balance,date,due_date,notes,status,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (invoice_no, customer, phone, total, paid, balance,
         datetime.now().strftime("%d-%m-%Y"), due_date, notes,
         "pending", session["user"])
    )
    conn.commit()
    conn.close()

    log_activity(session["user"], "ADD PENDING", f"{customer} — ₹{balance}")
    flash(f"✅ Pending payment added for {customer}!", "success")
    return redirect(url_for("pending.pending_list"))

# ===================== MARK PAID =====================
@pending.route("/pending/pay/<int:pid>", methods=["POST"])
@login_required
def mark_paid(pid):
    amount = float(request.form.get("amount", 0))

    conn = connect()
    p = conn.execute("SELECT * FROM pending_payments WHERE id=?", (pid,)).fetchone()

    if p:
        new_paid = round(p["paid"] + amount, 2)
        new_balance = round(p["balance"] - amount, 2)

        if new_balance <= 0:
            new_balance = 0
            status = "paid"
            flash(f"✅ {p['customer']} — Fully Paid!", "success")
        else:
            status = "pending"
            flash(f"💰 ₹{amount} received from {p['customer']}. Balance: ₹{new_balance}", "success")

        conn.execute(
            """UPDATE pending_payments
            SET paid=?, balance=?, status=?
            WHERE id=?""",
            (new_paid, new_balance, status, pid)
        )
        conn.commit()
        log_activity(session["user"], "PAYMENT RECEIVED",
                     f"{p['customer']} paid ₹{amount} | Balance: ₹{new_balance}")

    conn.close()
    return redirect(url_for("pending.pending_list"))

# ===================== UPDATE DUE DATE =====================
@pending.route("/pending/due/<int:pid>", methods=["POST"])
@login_required
def update_due(pid):
    due_date = request.form.get("due_date", "")
    conn = connect()
    conn.execute("UPDATE pending_payments SET due_date=? WHERE id=?", (due_date, pid))
    conn.commit()
    conn.close()
    flash("Due date updated!", "success")
    return redirect(url_for("pending.pending_list"))

# ===================== DELETE =====================
@pending.route("/pending/delete/<int:pid>")
@login_required
def delete_pending(pid):
    conn = connect()
    conn.execute("DELETE FROM pending_payments WHERE id=?", (pid,))
    conn.commit()
    conn.close()
    flash("Deleted!", "warning")
    return redirect(url_for("pending.pending_list"))

# ===================== WHATSAPP REMINDER =====================
@pending.route("/pending/whatsapp/<int:pid>")
@login_required
def whatsapp_reminder(pid):
    conn = connect()
    p = conn.execute("SELECT * FROM pending_payments WHERE id=?", (pid,)).fetchone()
    conn.close()

    if p:
        msg = (
            f"Dear {p['customer']},\n\n"
            f"This is a friendly reminder from Thanush Traders.\n\n"
            f"💰 Total Amount: ₹{p['total']}\n"
            f"✅ Amount Paid: ₹{p['paid']}\n"
            f"⏳ Balance Due: ₹{p['balance']}\n"
            f"📅 Due Date: {p['due_date'] or 'ASAP'}\n\n"
            f"Please clear the balance at your earliest convenience.\n\n"
            f"Thank you! 🙏\n"
            f"— Thanush Traders\n"
            f"📞 9487276244"
        )
        phone = p["phone"].replace(" ", "").replace("-", "")
        if not phone.startswith("91"):
            phone = "91" + phone
        wa_url = f"https://wa.me/{phone}?text={urllib.parse.quote(msg)}"
        return redirect(wa_url)

    return redirect(url_for("pending.pending_list"))

# ===================== API — for dashboard =====================
@pending.route("/api/pending_summary")
@login_required
def api_pending_summary():
    conn = connect()
    total = conn.execute(
        "SELECT SUM(balance) FROM pending_payments WHERE status='pending'"
    ).fetchone()[0] or 0
    count = conn.execute(
        "SELECT COUNT(*) FROM pending_payments WHERE status='pending'"
    ).fetchone()[0] or 0
    conn.close()
    return jsonify({"total_pending": total, "count": count})