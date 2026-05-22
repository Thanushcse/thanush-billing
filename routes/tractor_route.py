from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.db import connect, log_activity
from datetime import datetime
from functools import wraps
import base64, os

tractor = Blueprint("tractor", __name__)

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

def generate_daily_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:60px;'>" if logo_b64 else ""

    try:
        from datetime import datetime as dt
        date_obj = dt.strptime(data['date'], "%Y-%m-%d")
        date_str = date_obj.strftime("%d %B %Y")
    except:
        date_str = data.get('date', datetime.now().strftime("%d %B %Y"))

    customers = data['customers']
    grand_total = data['grand_total']
    paid_amount = float(data.get('paid_amount', 0))
    balance = round(grand_total - paid_amount, 2)

    rows = ""
    for i, c in enumerate(customers, 1):
        mat_lines = ""
        for m in c['mats']:
            load_part = f" ({m['load']})" if m.get('load') else ""
            qty_part = f"{m['qty']} × " if m.get('qty', 1) > 1 else ""
            unit_part = f" {m.get('unit','')}" if m.get('unit') else ""
            mat_lines += f"<div style='padding:2px 0;'>• {qty_part}{m['name']}{unit_part}{load_part} : <b>₹ {m['amount']:.2f}</b></div>"

        rows += f"""
        <tr>
            <td style="text-align:center;padding:10px 8px;font-weight:700;vertical-align:top;border-right:1px solid #f0d0b8;">{i}</td>
            <td style="padding:10px 8px;font-weight:700;color:#1a3c5e;vertical-align:top;border-right:1px solid #f0d0b8;">{c['name']}</td>
            <td style="padding:10px 8px;color:#555;vertical-align:top;border-right:1px solid #f0d0b8;">{c.get('place','—')}</td>
            <td style="padding:10px 8px;font-size:11px;color:#333;vertical-align:top;border-right:1px solid #f0d0b8;">{mat_lines}</td>
            <td style="padding:10px 8px;font-weight:800;color:#e67e22;text-align:right;vertical-align:top;">₹ {c['total']:.2f}</td>
        </tr>"""

    # Paid/Balance rows
    paid_rows = ""
    if paid_amount > 0:
        paid_rows = f"""
        <tr style="background:#e8f5e9;">
            <td colspan="4" style="text-align:right;padding:8px 10px;font-weight:700;color:#27ae60;border-right:1px solid #f0d0b8;">
                ✅ Paid Amount
            </td>
            <td style="padding:8px 10px;font-weight:800;color:#27ae60;text-align:right;">₹ {paid_amount:.2f}</td>
        </tr>
        <tr style="background:#fff3e0;">
            <td colspan="4" style="text-align:right;padding:8px 10px;font-weight:700;color:#c0392b;border-right:1px solid #f0d0b8;">
                ⏳ Balance Due
            </td>
            <td style="padding:8px 10px;font-weight:800;color:#c0392b;text-align:right;">₹ {balance:.2f}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
@page {{ size:A4; margin:8mm; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:11px; color:#222; background:#fff; }}
.page {{ width:210mm; min-height:297mm; margin:0 auto; padding:12mm; background:#fff; border:3px solid #e67e22; }}
.header {{ display:flex; justify-content:space-between; align-items:flex-start; padding-bottom:12px; border-bottom:3px solid #e67e22; margin-bottom:16px; }}
.company-name {{ font-size:22px; font-weight:800; color:#1a3c5e; }}
.company-sub {{ font-size:9.5px; color:#666; margin-top:3px; line-height:1.7; }}
.title-box {{ background:#e67e22; color:white; padding:6px 16px; border-radius:20px; font-size:11px; font-weight:700; letter-spacing:1px; }}
table {{ width:100%; border-collapse:collapse; }}
thead tr {{ background:#1a3c5e; color:white; }}
th {{ padding:10px 8px; font-weight:600; font-size:10px; text-align:left; border-right:1px solid rgba(255,255,255,0.2); }}
th:last-child {{ border-right:none; }}
td {{ border-bottom:1px solid #f0d0b8; }}
tr:hover td {{ background:#fffaf5; }}
.grand-row td {{ background:#e67e22!important; color:white; font-weight:800; font-size:13px; }}
.footer {{ margin-top:20px; display:flex; justify-content:space-between; border-top:2px solid #e67e22; padding-top:14px; }}
.sig-line {{ border-top:1px solid #aaa; margin-top:40px; padding-top:5px; font-size:9.5px; color:#777; text-align:center; min-width:130px; }}
.no-print {{ position:fixed; top:14px; right:14px; background:#e67e22; color:white; border:none; padding:10px 20px; border-radius:8px; font-size:13px; cursor:pointer; font-weight:600; z-index:999; }}
@media print {{ .no-print {{ display:none !important; }} }}
</style>
</head>
<body>
<button class="no-print" onclick="window.print()">🖨️ Print / Save PDF</button>
<div class="page">
    <div class="header">
        <div style="display:flex;gap:12px;align-items:center;">
            {logo_tag}
            <div>
                <div class="company-name">THANUSH TRADERS</div>
                <div class="company-sub">
                    📍 6/1171, Kettuvalasai, Pudhumadam Road, Uchipuli.<br>
                    📞 9487276244 &nbsp;|&nbsp; ✉ thanushtradersucp@gmail.com
                </div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="title-box">🚛 DAILY TRACTOR & LABOUR</div>
            <div style="font-size:13px;font-weight:700;color:#e67e22;margin-top:8px;">📅 {date_str}</div>
        </div>
    </div>

    <table>
        <thead>
            <tr>
                <th style="width:35px;text-align:center;">S.No</th>
                <th style="width:110px;">Customer Name</th>
                <th style="width:90px;">Place</th>
                <th>Materials</th>
                <th style="width:90px;text-align:right;">Total (₹)</th>
            </tr>
        </thead>
        <tbody>
            {rows}
            <tr class="grand-row">
                <td colspan="4" style="text-align:right;padding:12px 10px;border-right:1px solid rgba(255,255,255,0.3);">
                    Grand Total :
                </td>
                <td style="padding:12px 10px;text-align:right;">
                    ₹ {grand_total:.2f}
                </td>
            </tr>
            {paid_rows}
        </tbody>
    </table>

    <div class="footer">
        <div class="sig-line">Prepared By</div>
        <div style="font-size:9px;color:#aaa;text-align:center;align-self:flex-end;">
            Computer generated — Thanush Traders
        </div>
        <div>
            <div style="font-size:9.5px;color:#1a3c5e;font-weight:600;">For THANUSH TRADERS</div>
            <div class="sig-line">Authorized Signatory</div>
        </div>
    </div>
</div>
</body></html>"""

@tractor.route("/tractor")
@login_required
def tractor_bill():
    return render_template("tractor.html")

@tractor.route("/tractor/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()
    bill_no = "TRC-" + datetime.now().strftime("%Y%m%d%H%M%S")
    data['bill_no'] = bill_no

    html = generate_daily_html(data)

    customers = data.get('customers', [])
    grand_total = data.get('grand_total', 0)
    paid_amount = float(data.get('paid_amount', 0))
    balance = round(grand_total - paid_amount, 2)
    customer_names = ", ".join([c['name'] for c in customers[:3]])
    if len(customers) > 3:
        customer_names += f" +{len(customers)-3} more"

    conn = connect()
    conn.execute(
        """INSERT INTO invoices(invoice_no,customer,phone,address,customer_gst,
        items,taxable,cgst,sgst,total,paid,balance,date,html,bill_type,notes,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            bill_no, customer_names, '', '', '',
            str(customers), 0, 0, 0, grand_total, paid_amount, balance,
            datetime.now().strftime("%d-%m-%Y"), html,
            "Tractor Bill",
            f"Date: {data.get('date','')} | Customers: {len(customers)}",
            session["user"]
        )
    )
    conn.commit()
    conn.close()

    log_activity(session["user"], "TRACTOR DAILY BILL",
                 f"{bill_no} | {len(customers)} customers | ₹{grand_total}")

    return jsonify({"success": True, "bill_no": bill_no, "html": html})