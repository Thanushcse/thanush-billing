from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.db import connect, log_activity
from datetime import datetime
from functools import wraps
import base64, os

estimator = Blueprint("estimator", __name__)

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

def generate_estimate_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:65px;'>" if logo_b64 else ""

    try:
        from datetime import datetime as dt
        date_str = dt.strptime(data['date'], "%Y-%m-%d").strftime("%d-%m-%Y")
    except:
        date_str = datetime.now().strftime("%d-%m-%Y")

    items = data['items']
    gst_pct = data.get('gst_pct', 18)
    tot_weight = sum(i['weight'] for i in items)
    tot_sub = sum(i['amount'] for i in items)
    tot_gst = sum(i['gstAmt'] for i in items)
    tot_grand = sum(i['totalGst'] for i in items)

    # Number to words
    def n2w(n):
        n = int(n)
        ones = ["","One","Two","Three","Four","Five","Six","Seven","Eight","Nine",
                "Ten","Eleven","Twelve","Thirteen","Fourteen","Fifteen",
                "Sixteen","Seventeen","Eighteen","Nineteen"]
        tens = ["","","Twenty","Thirty","Forty","Fifty","Sixty","Seventy","Eighty","Ninety"]
        if n == 0: return "Zero"
        elif n < 20: return ones[n]
        elif n < 100: return tens[n//10] + (" " + ones[n%10] if n%10 else "")
        elif n < 1000: return ones[n//100] + " Hundred" + (" " + n2w(n%100) if n%100 else "")
        elif n < 100000: return n2w(n//1000) + " Thousand" + (" " + n2w(n%1000) if n%1000 else "")
        elif n < 10000000: return n2w(n//100000) + " Lakh" + (" " + n2w(n%100000) if n%100000 else "")
        else: return n2w(n//10000000) + " Crore" + (" " + n2w(n%10000000) if n%10000000 else "")

    words = n2w(int(tot_grand)) + " Rupees Only"

    rows = ""
    for i, item in enumerate(items, 1):
        brand = item['brand']
        mm = item['mm']
        weight = item['weight']
        pieces = item['pieces']
        amount = item['amount']
        gst_amt = item['gstAmt']
        total_gst = item['totalGst']
        taxable = item['taxable']

        rows += f"""
        <tr style="{'background:#fafafa' if i%2==0 else ''}">
            <td style="text-align:center;padding:8px 6px;">{i}</td>
            <td style="padding:8px 10px;font-weight:600;color:#1a3c5e;">{brand}</td>
            <td style="text-align:center;padding:8px 6px;font-weight:700;color:#b8360a;">{mm}</td>
            <td style="text-align:center;padding:8px 6px;">72141000</td>
            <td style="text-align:center;padding:8px 6px;">{pieces} nos</td>
            <td style="text-align:center;padding:8px 6px;font-weight:600;">{weight:.2f} kg</td>
            <td style="text-align:right;padding:8px 8px;">₹{taxable:.2f}</td>
            <td style="text-align:right;padding:8px 8px;color:#e05c00;">{gst_pct}%<br><small>₹{gst_amt:.2f}</small></td>
            <td style="text-align:right;padding:8px 8px;font-weight:700;color:#b8360a;">₹{total_gst:.2f}</td>
        </tr>"""

    cust_html = ""
    if data.get('customer'):
        cust_html = f"""
        <div style="background:#f4f7fb;border-radius:8px;padding:10px 14px;border-left:3px solid #b8360a;margin-bottom:12px;">
            <div style="font-size:8.5px;font-weight:700;color:#b8360a;text-transform:uppercase;letter-spacing:1px;margin-bottom:4px;">Quote For</div>
            <div style="font-size:13px;font-weight:700;color:#1a3c5e;">{data['customer']}</div>
            {f'<div style="font-size:11px;color:#555;">📞 {data["phone"]}</div>' if data.get('phone') else ''}
        </div>"""

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=Roboto+Mono:wght@400;600&display=swap');
@page {{ size:A4; margin:8mm; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:10.5px; color:#222; background:#fff; }}
.page {{ width:210mm; min-height:297mm; margin:0 auto; padding:11mm; background:#fff; border:3px solid #b8360a; }}
.header {{ display:flex; justify-content:space-between; align-items:flex-start; padding-bottom:12px; border-bottom:3px solid #b8360a; margin-bottom:12px; }}
.company-name {{ font-size:22px; font-weight:800; color:#1a3c5e; }}
.company-sub {{ font-size:9.5px; color:#666; margin-top:3px; line-height:1.6; }}
.badge {{ background:#b8360a; color:white; padding:6px 16px; border-radius:20px; font-size:11px; font-weight:700; letter-spacing:1px; }}
table {{ width:100%; border-collapse:collapse; margin-bottom:12px; font-size:10px; }}
thead tr {{ background:#b8360a; color:white; }}
th {{ padding:9px 6px; font-weight:600; font-size:9.5px; }}
td {{ border-bottom:1px solid #f0e0d0; }}
.summary-table {{ width:220px; border-collapse:collapse; font-size:10px; margin-left:auto; }}
.summary-table td {{ padding:5px 10px; border-bottom:1px solid #eee; }}
.summary-table td:last-child {{ text-align:right; font-family:'Roboto Mono',monospace; }}
.grand-row {{ background:#b8360a; color:white; font-weight:700; font-size:12px; }}
.words-box {{ background:#fff3e0; border-radius:6px; padding:8px 12px; font-size:10px; color:#b8360a; font-weight:600; margin-bottom:10px; border-left:3px solid #b8360a; }}
.footer {{ margin-top:20px; display:flex; justify-content:space-between; align-items:flex-end; border-top:2px solid #b8360a; padding-top:14px; }}
.sig-line {{ border-top:1px solid #aaa; margin-top:40px; padding-top:5px; font-size:9.5px; color:#777; text-align:center; min-width:130px; }}
.no-print {{ position:fixed; top:14px; right:14px; background:#b8360a; color:white; border:none; padding:10px 20px; border-radius:8px; font-size:13px; cursor:pointer; font-weight:600; z-index:999; }}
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
                    📞 9487276244 &nbsp;|&nbsp; ✉ thanushtradersucp@gmail.com<br>
                    <b>GSTIN:</b> 33BIDPP3757K1ZZ
                </div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="badge">⚙️ STEEL ESTIMATE</div>
            <div style="font-size:10px;color:#555;margin-top:6px;line-height:1.8;">
                <span style="font-family:'Roboto Mono',monospace;font-weight:700;color:#b8360a;">EST-{datetime.now().strftime('%Y%m%d%H%M%S')}</span><br>
                📅 {date_str}<br>
                <span style="color:#e05c00;font-size:9px;">Valid for 24 hours</span>
            </div>
        </div>
    </div>

    {cust_html}

    <table>
        <thead><tr>
            <th style="text-align:center;">#</th>
            <th style="text-align:left;padding-left:8px;">Brand</th>
            <th style="text-align:center;">MM</th>
            <th style="text-align:center;">HSN</th>
            <th style="text-align:center;">Pieces</th>
            <th style="text-align:center;">Weight (kg)</th>
            <th style="text-align:right;padding-right:6px;">Taxable ₹</th>
            <th style="text-align:right;">GST</th>
            <th style="text-align:right;padding-right:6px;">Total ₹</th>
        </tr></thead>
        <tbody>{rows}</tbody>
    </table>

    <div class="words-box">💰 {words}</div>

    <div style="display:flex;gap:14px;">
        <div style="flex:1;">
            <div style="background:#fff8f0;border-radius:6px;padding:10px 12px;border-left:3px solid #b8360a;font-size:10px;">
                <b style="color:#b8360a;">📋 Note</b><br>
                • Prices valid for 24 hours only<br>
                • GST @ {gst_pct}% included in total<br>
                • Subject to stock availability<br>
                • Rate may vary based on market
            </div>
        </div>
        <div>
            <table class="summary-table">
                <tr><td>Total Weight</td><td style="color:#b8360a;font-weight:700;">{tot_weight:.2f} kg</td></tr>
                <tr><td>Subtotal</td><td>₹{tot_sub:.2f}</td></tr>
                <tr><td>GST ({gst_pct}%)</td><td>₹{tot_gst:.2f}</td></tr>
                <tr class="grand-row"><td style="padding:8px 10px;">GRAND TOTAL</td><td style="padding:8px 10px;">₹{tot_grand:.2f}</td></tr>
            </table>
        </div>
    </div>

    <div class="footer">
        <div class="sig-line">Customer Signature</div>
        <div style="font-size:9px;color:#aaa;text-align:center;">Computer generated estimate — Not a Tax Invoice</div>
        <div>
            <div style="font-size:9.5px;color:#1a3c5e;font-weight:600;">For THANUSH TRADERS</div>
            <div class="sig-line">Authorized Signatory</div>
        </div>
    </div>
</div>
</body></html>"""

@estimator.route("/estimator")
@login_required
def estimator_page():
    return render_template("estimator.html")

@estimator.route("/estimator/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()
    html = generate_estimate_html(data)
    log_activity(session["user"], "STEEL ESTIMATE",
                 f"{data.get('customer','Guest')} | ₹{sum(i['totalGst'] for i in data['items']):.2f}")
    return jsonify({"success": True, "html": html})