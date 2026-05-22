from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.db import connect, log_activity
from datetime import datetime
from functools import wraps

godown = Blueprint("godown", __name__)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated

def generate_godown_html(data):
    import base64, os

    def get_base64(file):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.join(base_dir, '..')
            for path in [
                os.path.join(parent_dir, file),
                os.path.join(base_dir, file),
                file
            ]:
                if os.path.exists(path):
                    with open(path, "rb") as f:
                        return base64.b64encode(f.read()).decode()
        except:
            pass
        return ""

    logo_b64  = get_base64("logo.png")
    stamp_b64 = get_base64("stamp.png")

    logo_tag  = f"<img src='data:image/png;base64,{logo_b64}' style='height:65px;'>" if logo_b64 else ""
    stamp_tag = f"<img src='data:image/png;base64,{stamp_b64}' style='height:110px;opacity:0.85;transform:rotate(-15deg);'>" if stamp_b64 else ""

    # Format date nicely
    try:
        d = datetime.strptime(data["date"], "%Y-%m-%d")
        date_str = d.strftime("%d-%m-%Y")
    except:
        date_str = data["date"]

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=Roboto+Mono:wght@400;600&display=swap');
@page {{ size:A4; margin:8mm; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:11px; color:#222; background:#fff; }}

.page {{
    width:210mm; min-height:297mm;
    margin:0 auto; padding:12mm;
    background:#fff;
    border:3px solid #1a3c5e;
}}

/* HEADER */
.header {{
    display:flex; justify-content:space-between; align-items:flex-start;
    padding-bottom:12px; border-bottom:3px solid #1a3c5e; margin-bottom:16px;
}}
.shop-name {{ font-size:22px; font-weight:800; color:#1a3c5e; letter-spacing:-0.5px; }}
.shop-sub {{ font-size:9.5px; color:#666; margin-top:3px; line-height:1.8; }}
.badge {{
    background:#1a3c5e; color:white;
    padding:6px 18px; border-radius:20px;
    font-size:12px; font-weight:700; letter-spacing:1px;
}}
.challan-meta {{
    font-size:10px; color:#555; text-align:right;
    margin-top:6px; line-height:1.8;
}}
.challan-no {{
    font-family:'Roboto Mono',monospace;
    font-weight:700; color:#1a3c5e; font-size:12px;
}}

/* TO BOX */
.to-box {{
    background:#f4f7fb; border-radius:10px;
    padding:14px 18px; border-left:4px solid #1a3c5e;
    margin-bottom:16px;
}}
.to-label {{
    font-size:9px; font-weight:700; color:#1a3c5e;
    text-transform:uppercase; letter-spacing:1px; margin-bottom:6px;
}}
.to-value {{ font-size:16px; font-weight:800; color:#111; }}

/* CONTENT BOX */
.content-section {{
    margin-bottom:16px;
}}
.content-label {{
    font-size:9px; font-weight:700; color:#1a3c5e;
    text-transform:uppercase; letter-spacing:1px;
    margin-bottom:8px;
    border-left:3px solid #1a3c5e; padding-left:8px;
}}
.content-box {{
    border:2px solid #1a3c5e; border-radius:10px;
    padding:16px 18px; min-height:120px;
    font-size:12px; line-height:2; color:#333;
    white-space:pre-wrap;
}}

/* DELIVERY DETAILS */
.delivery-row {{
    display:flex; gap:16px; margin-bottom:20px;
}}
.delivery-item {{
    flex:1; background:#f4f7fb;
    border-radius:10px; padding:12px 16px;
    border-left:3px solid #1a3c5e;
}}
.delivery-item-label {{
    font-size:9px; font-weight:700; color:#888;
    text-transform:uppercase; letter-spacing:0.5px; margin-bottom:4px;
}}
.delivery-item-value {{
    font-size:14px; font-weight:700; color:#1a3c5e;
}}

/* SIGNATURE */
.sig-section {{
    display:flex; justify-content:space-between;
    margin-top:30px; padding-top:16px;
    border-top:2px solid #1a3c5e;
}}
.sig-box {{ text-align:center; min-width:150px; }}
.sig-line {{
    border-top:1px solid #aaa; margin-top:50px;
    padding-top:6px; font-size:10px; color:#777;
}}

/* PRINT BUTTON */
.no-print {{
    position:fixed; top:14px; right:14px;
    background:#1a3c5e; color:white; border:none;
    padding:10px 20px; border-radius:8px;
    font-size:13px; cursor:pointer;
    font-family:'Poppins',sans-serif; font-weight:600;
    box-shadow:0 4px 12px rgba(26,60,94,0.3);
    z-index:999;
}}

@media print {{
    .no-print {{ display:none !important; }}
    .page {{ padding:8mm; border:3px solid #1a3c5e; }}
}}
</style>
</head>
<body>
<button class="no-print" onclick="window.print()">🖨️ Print / Save PDF</button>
<div class="page">

    <!-- HEADER -->
    <div class="header">
        <div style="display:flex;gap:12px;align-items:center;">
            {logo_tag}
            <div>
                <div class="shop-name">THANUSH TRADERS</div>
                <div class="shop-sub">
                    📍 6/1171, Kettuvalasai, Pudhumadam Road, Uchipuli.<br>
                    📞 9487276244 &nbsp;|&nbsp; ✉ thanushtradersucp@gmail.com<br>
                    <b>GSTIN:</b> 33BIDPP3757K1ZZ
                </div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="badge">GODOWN BILL</div>
            <div class="challan-meta">
                <span class="challan-no">{data['challan_no']}</span><br>
                📅 {date_str}
            </div>
        </div>
    </div>

    <!-- TO -->
    <div class="to-box">
        <div class="to-label">To</div>
        <div class="to-value">{data['to']}</div>
    </div>

    <!-- CONTENT -->
    <div class="content-section">
        <div class="content-label">Content / Items</div>
        <div class="content-box">{data['content'] or '—'}</div>
    </div>

    <!-- DELIVERY DETAILS -->
    <div class="delivery-row">
        <div class="delivery-item">
            <div class="delivery-item-label">🚗 Driver Name</div>
            <div class="delivery-item-value">{data['driver'] or '—'}</div>
        </div>
        <div class="delivery-item">
            <div class="delivery-item-label">🚛 Vehicle No</div>
            <div class="delivery-item-value">{data['vehicle'] or '—'}</div>
        </div>
        <div class="delivery-item">
            <div class="delivery-item-label">📅 Date</div>
            <div class="delivery-item-value">{date_str}</div>
        </div>
    </div>

    <!-- SIGNATURE -->
    <div class="sig-section">
        <div class="sig-box">
            <div class="sig-line">Receiver Signature</div>
        </div>
        <div style="text-align:center;font-size:9px;color:#aaa;">
            Computer generated document.
        </div>

        <!-- ✅ FOR THANUSH TRADERS with STAMP -->
        <div class="sig-box" style="position:relative;">
            <div style="
                position:absolute;
                top:-55px;
                right:-10px;
                padding:6px;
            ">
                {stamp_tag}
            </div>
            <div class="sig-line">Authorized Signatory</div>
        </div>

    </div>

</div>
</body>
</html>"""

@godown.route("/godown")
@login_required
def godown_bill():
    return render_template("godown.html")

@godown.route("/godown/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()

    challan_no = data.get("challan_no") or "GDN-" + datetime.now().strftime("%Y%m%d%H%M%S")
    data["challan_no"] = challan_no

    html = generate_godown_html(data)

    # Save to invoices table
    conn = connect()
    conn.execute(
        """INSERT INTO invoices(invoice_no,customer,phone,address,customer_gst,
        items,taxable,cgst,sgst,total,paid,balance,date,html,bill_type,notes,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            challan_no,
            data.get("to", ""),
            "",
            "",
            "",
            data.get("content", ""),
            0, 0, 0, 0, 0, 0,
            datetime.now().strftime("%d-%m-%Y"),
            html,
            "Godown Bill",
            f"Driver: {data.get('driver','')} | Vehicle: {data.get('vehicle','')}",
            session["user"]
        )
    )
    conn.commit()
    conn.close()

    log_activity(session["user"], "GODOWN BILL", f"{challan_no} → {data.get('to','')}")

    return jsonify({"success": True, "challan_no": challan_no, "html": html})