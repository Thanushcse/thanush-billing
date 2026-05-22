from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from models.db import connect, log_activity
from datetime import datetime
from functools import wraps
import base64, os

tractor_maint = Blueprint("tractor_maint", __name__)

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

def format_date(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m/%Y")
    except:
        return d

def generate_maintenance_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:55px;'>" if logo_b64 else ""

    # Month display
    try:
        month_dt = datetime.strptime(data['month'], "%Y-%m")
        month_str = month_dt.strftime("%B %Y")
    except:
        month_str = data.get('month', '')

    trips = data.get('trips', [])
    expenses = data.get('expenses', [])
    opening_balance = float(data.get('opening_balance', 0))

    # Calculations
    total_trips = sum(t['tripCount'] for t in trips)
    total_income = sum(t['total'] for t in trips)
    total_driver = sum(t.get('driver', 0) for t in trips)
    total_fuel = sum(t.get('fuel', 0) for t in trips)
    total_km = sum(t.get('km', 0) for t in trips)
    total_maint = sum(e['amount'] for e in expenses)
    total_expenses = total_driver + total_fuel + total_maint + opening_balance
    net_profit = total_income - total_expenses

    # Sort trips by date
    sorted_trips = sorted(trips, key=lambda x: x['date'])

    # Trip rows
    trip_rows = ""
    for i, t in enumerate(sorted_trips, 1):
        profit_row = round(t['total'] - t.get('driver',0) - t.get('fuel',0), 2)
        trip_rows += f"""
        <tr style="{'background:#fafafa' if i%2==0 else ''}">
            <td style="text-align:center;padding:7px 6px;border-right:1px solid #f0d0b8;">{i}</td>
            <td style="padding:7px 8px;border-right:1px solid #f0d0b8;font-weight:600;">{format_date(t['date'])}</td>
            <td style="padding:7px 8px;border-right:1px solid #f0d0b8;color:#1a3c5e;font-weight:600;">{t['place']}</td>
            <td style="text-align:center;padding:7px 6px;border-right:1px solid #f0d0b8;">{t['tripCount']}</td>
            <td style="text-align:right;padding:7px 8px;border-right:1px solid #f0d0b8;">₹{t['rent']}</td>
            <td style="text-align:right;padding:7px 8px;border-right:1px solid #f0d0b8;font-weight:700;color:#27ae60;">₹{t['total']}</td>
            <td style="text-align:right;padding:7px 8px;border-right:1px solid #f0d0b8;color:#e05c00;">₹{t.get('driver',0)}</td>
            <td style="text-align:right;padding:7px 8px;border-right:1px solid #f0d0b8;color:#e05c00;">₹{t.get('fuel',0)}</td>
            <td style="text-align:right;padding:7px 8px;border-right:1px solid #f0d0b8;color:#888;">{t.get('km',0)} km</td>
            <td style="text-align:right;padding:7px 8px;font-weight:700;color:{'#27ae60' if profit_row>=0 else '#c0392b'};">₹{profit_row}</td>
        </tr>"""

    # Total row
    trip_rows += f"""
    <tr style="background:#e67e22;color:white;font-weight:700;">
        <td colspan="3" style="padding:9px 10px;text-align:right;border-right:1px solid rgba(255,255,255,0.3);">TOTAL</td>
        <td style="text-align:center;padding:9px 6px;border-right:1px solid rgba(255,255,255,0.3);">{total_trips}</td>
        <td style="border-right:1px solid rgba(255,255,255,0.3);"></td>
        <td style="text-align:right;padding:9px 8px;border-right:1px solid rgba(255,255,255,0.3);">₹{total_income}</td>
        <td style="text-align:right;padding:9px 8px;border-right:1px solid rgba(255,255,255,0.3);">₹{total_driver}</td>
        <td style="text-align:right;padding:9px 8px;border-right:1px solid rgba(255,255,255,0.3);">₹{total_fuel}</td>
        <td style="text-align:right;padding:9px 8px;border-right:1px solid rgba(255,255,255,0.3);">{total_km} km</td>
        <td style="text-align:right;padding:9px 8px;">₹{round(net_profit,2)}</td>
    </tr>"""

    # Expense rows
    exp_rows = ""
    for i, e in enumerate(sorted(expenses, key=lambda x: x['date']), 1):
        exp_rows += f"""
        <tr style="{'background:#fafafa' if i%2==0 else ''}">
            <td style="text-align:center;padding:7px 6px;border-right:1px solid #f0d0b8;">{i}</td>
            <td style="padding:7px 8px;border-right:1px solid #f0d0b8;font-weight:600;">{format_date(e['date'])}</td>
            <td style="padding:7px 8px;border-right:1px solid #f0d0b8;color:#e67e22;font-weight:600;">{e['type']}</td>
            <td style="padding:7px 8px;border-right:1px solid #f0d0b8;color:#555;">{e.get('notes','—')}</td>
            <td style="text-align:right;padding:7px 8px;font-weight:700;color:#c0392b;">₹{e['amount']}</td>
        </tr>"""

    if not exp_rows:
        exp_rows = '<tr><td colspan="5" style="text-align:center;padding:12px;color:#888;">No maintenance expenses</td></tr>'

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
@page {{ size:A4; margin:8mm; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:10.5px; color:#222; background:#fff; }}
.page {{ width:210mm; min-height:297mm; margin:0 auto; padding:10mm; background:#fff; border:3px solid #e67e22; }}
.header {{ display:flex; justify-content:space-between; align-items:flex-start; padding-bottom:12px; border-bottom:3px solid #e67e22; margin-bottom:14px; }}
.company-name {{ font-size:20px; font-weight:800; color:#1a3c5e; }}
.company-sub {{ font-size:9.5px; color:#666; margin-top:3px; line-height:1.7; }}
.badge {{ background:#e67e22; color:white; padding:6px 16px; border-radius:20px; font-size:11px; font-weight:700; letter-spacing:1px; }}
table {{ width:100%; border-collapse:collapse; margin-bottom:14px; font-size:10px; }}
thead tr {{ background:#1a3c5e; color:white; }}
th {{ padding:9px 6px; font-weight:600; font-size:9.5px; border-right:1px solid rgba(255,255,255,0.2); }}
th:last-child {{ border-right:none; }}
td {{ border-bottom:1px solid #f0d0b8; }}
.summary-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:14px; }}
.sum-box {{ background:#f4f7fb; border-radius:8px; padding:10px 14px; border-left:3px solid #e67e22; }}
.sum-label {{ font-size:9px; color:#888; text-transform:uppercase; letter-spacing:0.5px; margin-bottom:3px; }}
.sum-value {{ font-size:15px; font-weight:800; color:#1a3c5e; }}
.profit-box {{ background:linear-gradient(135deg,#1a3c5e,#2c5282); border-radius:10px; padding:12px 16px; color:white; text-align:center; }}
.footer {{ margin-top:16px; display:flex; justify-content:space-between; border-top:2px solid #e67e22; padding-top:12px; }}
.sig-line {{ border-top:1px solid #aaa; margin-top:40px; padding-top:5px; font-size:9px; color:#777; text-align:center; min-width:120px; }}
.no-print {{ position:fixed; top:14px; right:14px; background:#e67e22; color:white; border:none; padding:10px 20px; border-radius:8px; font-size:13px; cursor:pointer; font-weight:600; z-index:999; }}
@media print {{ .no-print {{ display:none !important; }} }}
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
                <div class="company-name">THANUSH TRADERS</div>
                <div class="company-sub">
                    📍 6/1171, Kettuvalasai, Pudhumadam Road, Uchipuli.<br>
                    📞 9487276244
                </div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="badge">🚛 TRACTOR MAINTENANCE</div>
            <div style="font-size:12px;font-weight:700;color:#e67e22;margin-top:8px;">{month_str}</div>
            <div style="font-size:10px;color:#555;margin-top:4px;line-height:1.8;">
                🚛 {data.get('vehicle_no','—')}<br>
                👷 {data.get('driver','—')}
            </div>
        </div>
    </div>

    <!-- SUMMARY BOXES -->
    <div class="summary-grid">
        <div class="sum-box">
            <div class="sum-label">Opening Balance (Due)</div>
            <div class="sum-value" style="color:#c0392b;">₹{opening_balance:.0f}</div>
        </div>
        <div class="sum-box">
            <div class="sum-label">Total Trips Done</div>
            <div class="sum-value">{total_trips} trips</div>
        </div>
        <div class="sum-box">
            <div class="sum-label">Total Income</div>
            <div class="sum-value" style="color:#27ae60;">₹{total_income:.0f}</div>
        </div>
        <div class="sum-box">
            <div class="sum-label">Total KM Covered</div>
            <div class="sum-value">{total_km:.0f} km</div>
        </div>
    </div>

    <!-- TRIP TABLE -->
    <div style="font-size:11px;font-weight:700;color:#e67e22;margin-bottom:6px;border-left:3px solid #e67e22;padding-left:8px;">
        🚛 DAILY TRIP RECORD
    </div>
    <table>
        <thead><tr>
            <th style="text-align:center;width:25px;">#</th>
            <th>Date</th>
            <th>Place</th>
            <th style="text-align:center;">Trips</th>
            <th style="text-align:right;">Rent/Trip</th>
            <th style="text-align:right;">Income</th>
            <th style="text-align:right;">Driver ₹</th>
            <th style="text-align:right;">Fuel ₹</th>
            <th style="text-align:right;">KM</th>
            <th style="text-align:right;">Net</th>
        </tr></thead>
        <tbody>{trip_rows}</tbody>
    </table>

    <!-- EXPENSE TABLE -->
    <div style="font-size:11px;font-weight:700;color:#e67e22;margin-bottom:6px;border-left:3px solid #e67e22;padding-left:8px;">
        🔧 MAINTENANCE & EXPENSES
    </div>
    <table>
        <thead><tr>
            <th style="text-align:center;width:25px;">#</th>
            <th>Date</th>
            <th>Expense Type</th>
            <th>Notes</th>
            <th style="text-align:right;">Amount</th>
        </tr></thead>
        <tbody>{exp_rows}</tbody>
    </table>

    <!-- FINAL SUMMARY -->
    <div style="background:#f4f7fb;border-radius:10px;padding:12px 16px;margin-bottom:14px;">
        <div style="font-size:11px;font-weight:700;color:#1a3c5e;margin-bottom:8px;">💰 FINANCIAL SUMMARY</div>
        <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;">
            <span>Opening Balance (Previous Due)</span><span style="color:#c0392b;font-weight:700;">+ ₹{opening_balance:.2f}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;">
            <span>Total Trip Income</span><span style="color:#27ae60;font-weight:700;">₹{total_income:.2f}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;">
            <span>Driver Cost</span><span style="color:#e05c00;">- ₹{total_driver:.2f}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;">
            <span>Fuel Cost</span><span style="color:#e05c00;">- ₹{total_fuel:.2f}</span>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:4px;">
            <span>Maintenance Expenses</span><span style="color:#e05c00;">- ₹{total_maint:.2f}</span>
        </div>
        <hr style="margin:8px 0;border-color:#dde3ea;">
        <div style="display:flex;justify-content:space-between;font-size:14px;font-weight:800;color:{'#27ae60' if net_profit>=0 else '#c0392b'};">
            <span>{'Net Profit' if net_profit>=0 else 'Net Loss / Due'}</span>
            <span>₹{abs(net_profit):.2f}</span>
        </div>
    </div>

    <!-- FOOTER -->
    <div class="footer">
        <div class="sig-line">Driver Signature</div>
        <div style="font-size:9px;color:#aaa;text-align:center;align-self:flex-end;">
            Generated: {datetime.now().strftime("%d-%m-%Y %H:%M")}
        </div>
        <div>
            <div style="font-size:9.5px;color:#1a3c5e;font-weight:600;">For THANUSH TRADERS</div>
            <div class="sig-line">Owner Signature</div>
        </div>
    </div>
</div>
</body></html>"""

@tractor_maint.route("/tractor/maintenance")
@login_required
def maintenance_page():
    return render_template("tractor_maintenance.html")

@tractor_maint.route("/tractor/maintenance/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json()
    html = generate_maintenance_html(data)

    trips = data.get('trips', [])
    total_income = sum(t['total'] for t in trips)

    log_activity(session["user"], "TRACTOR MAINTENANCE",
                 f"{data.get('vehicle_no','?')} | {data.get('month','')} | ₹{total_income}")

    return jsonify({"success": True, "html": html})