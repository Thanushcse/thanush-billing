from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.db import connect, log_activity
from datetime import datetime
from functools import wraps
import base64, os

mini_bill = Blueprint("mini_bill", __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

def get_base64(file):
    try:
        paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', file),
            file,
        ]
        for p in paths:
            if os.path.exists(p):
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
    except:
        pass
    return ""

def generate_mini_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:55px;'>" if logo_b64 else ""

    try:
        from datetime import datetime as dt
        d = dt.strptime(data['date'], "%Y-%m-%d")
        date_str = d.strftime("%d/%m/%Y")
        time_str = datetime.now().strftime("%I:%M %p")
    except:
        date_str = datetime.now().strftime("%d/%m/%Y")
        time_str = datetime.now().strftime("%I:%M %p")

    items = data['items']
    goods_value = data['goods_value']
    discount = data['discount']
    bill_amount = data['bill_amount']
    paid = data.get('paid', 0)
    balance = data.get('balance', 0)
    total_items = len(items)
    total_qty = sum(i['qty'] for i in items)

    # Build item rows
    rows = ""
    for i, item in enumerate(items):
        rows += f"""
        <tr>
            <td style="padding:5px 6px;border-bottom:1px dashed #ccc;font-size:12px;">{item['name']}</td>
            <td style="padding:5px 4px;border-bottom:1px dashed #ccc;text-align:center;font-size:12px;">{item['qty']}</td>
            <td style="padding:5px 4px;border-bottom:1px dashed #ccc;text-align:right;font-size:12px;">{item['rate']:.2f}</td>
            <td style="padding:5px 6px;border-bottom:1px dashed #ccc;text-align:right;font-size:12px;font-weight:700;">{item['amt']:.2f}</td>
        </tr>"""

    # Customer line
    cust_line = ""
    if data.get('customer') or data.get('phone'):
        cust_line = f"""
        <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
            <span>Cus_Name: <b>{data.get('customer','—')}</b></span>
            <span>Mob: <b>{data.get('phone','—')}</b></span>
        </div>"""

    # Paid/Balance rows
    paid_html = ""
    if paid > 0:
        paid_html = f"""
        <div style="display:flex;justify-content:space-between;font-size:12px;">
            <span>Paid Amount</span><span style="font-weight:700;color:#27ae60;">₹ {paid:.2f}</span>
        </div>"""
    if balance > 0:
        paid_html += f"""
        <div style="display:flex;justify-content:space-between;font-size:12px;">
            <span>Balance Due</span><span style="font-weight:700;color:#c0392b;">₹ {balance:.2f}</span>
        </div>"""

    disc_html = ""
    if discount > 0:
        disc_html = f"""
        <div style="display:flex;justify-content:space-between;font-size:12px;">
            <span>Dis Amt</span><span>₹ {discount:.2f}</span>
        </div>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');
@page {{
    size: A4;
    margin: 8mm;
}}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:12px; color:#111; background:white; }}

.bill-wrap {{
    width: 190mm;
    max-width: 190mm;
    margin: 0 auto;
    padding: 10mm;
    border: 2px solid #111;
}}

/* Header */
.bill-header {{
    text-align: center;
    border-bottom: 2px solid #111;
    padding-bottom: 10px;
    margin-bottom: 10px;
}}
.shop-name {{
    font-size: 22px;
    font-weight: 800;
    color: #1a3c5e;
    letter-spacing: 1px;
    margin: 6px 0 2px;
}}
.shop-sub {{
    font-size: 11px;
    color: #333;
    line-height: 1.6;
}}
.bill-title {{
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
    margin-bottom: 6px;
    color: #333;
}}

/* Bill meta */
.bill-meta {{
    font-size: 12px;
    border-bottom: 1px dashed #999;
    padding-bottom: 8px;
    margin-bottom: 8px;
}}

/* Table */
table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 8px;
}}
thead tr {{
    border-top: 2px solid #111;
    border-bottom: 2px solid #111;
}}
th {{
    padding: 7px 6px;
    font-size: 12px;
    font-weight: 700;
    text-align: left;
}}
th:not(:first-child) {{ text-align: center; }}
th:last-child {{ text-align: right; }}

/* Summary */
.summary {{
    border-top: 2px solid #111;
    padding-top: 8px;
    margin-top: 4px;
}}
.bill-amount-row {{
    display: flex;
    justify-content: space-between;
    font-size: 16px;
    font-weight: 800;
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px solid #111;
}}

/* Footer */
.bill-footer {{
    text-align: center;
    margin-top: 14px;
    padding-top: 10px;
    border-top: 2px dashed #999;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 1px;
}}

.no-print {{
    position: fixed;
    top: 14px;
    right: 14px;
    background: #1a3c5e;
    color: white;
    border: none;
    padding: 10px 20px;
    border-radius: 8px;
    font-size: 13px;
    cursor: pointer;
    font-weight: 600;
    z-index: 999;
}}
@media print {{ .no-print {{ display:none !important; }} }}
</style>
</head>
<body>
<button class="no-print" onclick="window.print()">🖨️ Print</button>

<div class="bill-wrap">

    <!-- HEADER -->
    <div class="bill-header">
        <div class="bill-title">CASH BILL</div>
        <div style="text-align:center;">
            {logo_tag}
            <div class="shop-name">THANUSH TRADERS</div>
            <div class="shop-sub">
                6/1171, Kettuvalasai, Pudhumadam Road, Uchipuli - 623532<br>
                Ph:- 9487276244
            </div>
        </div>
    </div>

    <!-- BILL META -->
    <div class="bill-meta">
        {cust_line}
        <div style="display:flex;justify-content:space-between;">
            <span>Bill No : <b>{data['bill_no']}</b></span>
            <span>Date: <b>{date_str} {time_str}</b></span>
        </div>
    </div>

    <!-- ITEMS TABLE -->
    <table>
        <thead>
            <tr>
                <th style="width:50%;">PRODUCT NAME</th>
                <th style="text-align:center;width:12%;">Qty</th>
                <th style="text-align:right;width:18%;">Rate</th>
                <th style="text-align:right;width:20%;">AMT</th>
            </tr>
        </thead>
        <tbody>
            {rows}
        </tbody>
    </table>

    <!-- SUMMARY -->
    <div class="summary">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;">
            <span>Tot Items: <b>{total_items}</b> &nbsp;&nbsp; Total Qty: <b>{total_qty}</b></span>
            <span>Goods Value : <b>{goods_value:.2f}</b></span>
        </div>
        {disc_html}
        {paid_html}
        <div class="bill-amount-row">
            <span>BILL AMOUNT:</span>
            <span>₹ {bill_amount:.2f}</span>
        </div>
    </div>

    <!-- FOOTER -->
    <div class="bill-footer">
        ! Thank You ! Visit Again !
    </div>

</div>
</body></html>"""

@mini_bill.route("/mini_bill")
@login_required
def mini_bill_page():
    return render_template("mini_bill.html")

@mini_bill.route("/mini_bill/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()

    if not data.get('bill_no'):
        data['bill_no'] = "TT-" + datetime.now().strftime("%y%m%d-%H%M")

    html = generate_mini_html(data)

    # Save to invoices
    conn = connect()
    conn.execute(
        """INSERT INTO invoices(invoice_no,customer,phone,address,customer_gst,
        items,taxable,cgst,sgst,total,paid,balance,date,html,bill_type,notes,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            data['bill_no'],
            data.get('customer', 'Walk-in'),
            data.get('phone', ''),
            '', '',
            str(data['items']),
            0, 0, 0,
            data['bill_amount'],
            data.get('paid', 0),
            data.get('balance', 0),
            datetime.now().strftime("%d-%m-%Y"),
            html,
            "Mini Bill",
            f"Items: {len(data['items'])}",
            session["user"]
        )
    )
    conn.commit()
    conn.close()

    log_activity(session["user"], "MINI BILL",
                 f"{data['bill_no']} | {data.get('customer','Walk-in')} | ₹{data['bill_amount']}")

    return jsonify({"success": True, "bill_no": data['bill_no'], "html": html})