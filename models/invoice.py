import base64
import qrcode
from io import BytesIO
import os
from config import SHOP_NAME, SHOP_ADDRESS, SHOP_PHONE, SHOP_EMAIL, SHOP_GST
from config import BANK_NAME, BANK_ACCOUNT, BANK_IFSC, BANK_HOLDER, UPI_ID

def get_base64(file):
    try:
        paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', file),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), file),
            file,
        ]
        for p in paths:
            if os.path.exists(p):
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
        return ""
    except:
        return ""

def generate_qr(amount):
    qr = qrcode.make(f"upi://pay?pa={UPI_ID}&pn={SHOP_NAME}&am={amount}&cu=INR")
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()

def number_to_words(n):
    if n < 0:
        return "Minus " + number_to_words(-n)
    n = int(n)
    ones = ["","One","Two","Three","Four","Five","Six","Seven","Eight","Nine",
            "Ten","Eleven","Twelve","Thirteen","Fourteen","Fifteen",
            "Sixteen","Seventeen","Eighteen","Nineteen"]
    tens = ["","","Twenty","Thirty","Forty","Fifty","Sixty","Seventy","Eighty","Ninety"]
    if n == 0: return "Zero"
    elif n < 20: return ones[n]
    elif n < 100: return tens[n//10] + (" " + ones[n%10] if n%10 else "")
    elif n < 1000: return ones[n//100] + " Hundred" + (" and " + number_to_words(n%100) if n%100 else "")
    elif n < 100000: return number_to_words(n//1000) + " Thousand" + (" " + number_to_words(n%1000) if n%1000 else "")
    elif n < 10000000: return number_to_words(n//100000) + " Lakh" + (" " + number_to_words(n%100000) if n%100000 else "")
    else: return number_to_words(n//10000000) + " Crore" + (" " + number_to_words(n%10000000) if n%10000000 else "")

def get_common_styles(badge_color="#1a3c5e"):
    return f"""
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&family=Roboto+Mono:wght@400;600&display=swap');
@page {{ size:A4; margin:8mm; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ font-family:'Poppins',sans-serif; font-size:10.5px; color:#222; background:#fff; }}
.a4-page {{ width:210mm; min-height:297mm; margin:0 auto; padding:10mm; position:relative; background:#fff; border:3px solid #1a3c5e; box-shadow:0 0 10px rgba(0,0,0,0.15); }}
.header {{ display:flex; justify-content:space-between; align-items:flex-start; padding-bottom:12px; border-bottom:3px solid #1a3c5e; margin-bottom:12px; }}
.company-name {{ font-size:22px; font-weight:800; color:#1a3c5e; letter-spacing:-0.5px; line-height:1.1; }}
.company-sub {{ font-size:9.5px; color:#666; margin-top:3px; line-height:1.6; }}
.invoice-badge {{ background:{badge_color}; color:white; padding:6px 16px; border-radius:20px; font-size:11px; font-weight:700; letter-spacing:1px; }}
.invoice-meta {{ font-size:10px; color:#555; text-align:right; margin-top:6px; line-height:1.8; }}
.invoice-no {{ font-family:'Roboto Mono',monospace; font-weight:600; color:#1a3c5e; font-size:11px; }}
.bill-box {{ background:#f4f7fb; border-radius:8px; padding:10px 14px; border-left:3px solid #1a3c5e; margin-bottom:12px; }}
.bill-label {{ font-size:8.5px; font-weight:700; color:#1a3c5e; text-transform:uppercase; letter-spacing:1px; margin-bottom:5px; }}
.bill-name {{ font-size:13px; font-weight:700; color:#111; margin-bottom:2px; }}
.bill-detail {{ font-size:10px; color:#555; line-height:1.7; }}
.items-table {{ width:100%; border-collapse:collapse; margin-bottom:12px; font-size:10px; }}
.items-table thead tr {{ background:#1a3c5e; color:white; }}
.items-table th {{ padding:8px 6px; font-weight:600; font-size:9.5px; border-right:1px solid rgba(255,255,255,0.2); }}
.items-table th:last-child {{ border-right:none; }}
.items-table td {{ border-bottom:1px solid #e8edf3; border-right:1px solid #e8edf3; }}
.items-table td:last-child {{ border-right:none; }}
.summary-table {{ width:220px; border-collapse:collapse; font-size:10px; margin-left:auto; }}
.summary-table td {{ padding:5px 10px; border-bottom:1px solid #eee; }}
.summary-table td:last-child {{ text-align:right; font-family:'Roboto Mono',monospace; }}
.summary-total {{ background:#1a3c5e; color:white; font-weight:700; font-size:11px; }}
.footer {{ margin-top:20px; display:flex; justify-content:space-between; align-items:flex-end; border-top:2px solid #1a3c5e; padding-top:14px; font-size:10px; color:#555; }}
.sig-line {{ border-top:1px solid #aaa; margin-top:40px; padding-top:5px; font-size:9.5px; color:#777; text-align:center; min-width:140px; }}
.no-print {{ position:fixed; top:14px; right:14px; background:#1a3c5e; color:white; border:none; padding:10px 20px; border-radius:8px; font-size:13px; cursor:pointer; font-family:'Poppins',sans-serif; font-weight:600; box-shadow:0 4px 12px rgba(26,60,94,0.3); z-index:999; }}
.words-box {{ background:#f4f7fb; border-radius:6px; padding:8px 12px; font-size:10px; color:#1a3c5e; font-weight:600; margin-bottom:10px; border-left:3px solid #1a3c5e; }}
table {{ page-break-inside:auto; }}
tr {{ page-break-inside:avoid; }}
thead {{ display:table-header-group; }}
@media print {{ .no-print {{ display:none !important; }} .a4-page {{ padding:6mm; border:3px solid #1a3c5e; }} }}
"""

def get_payment_section(data):
    if data.get("balance", 0) > 0:
        qr = generate_qr(data["balance"])
        return f"""
        <div style="text-align:center;margin-top:16px;width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;">
            <div style="font-size:11px;font-weight:600;color:#555;margin-bottom:6px;">📲 Scan & Pay Balance Amount</div>
            <img src='data:image/png;base64,{qr}' style='width:120px;border:3px solid #eee;border-radius:8px;display:block;margin:0 auto;'>
            <div style="font-size:10px;color:#888;margin-top:4px;">UPI · {UPI_ID}</div>
        </div>"""
    else:
        paid_b64 = get_base64("paid.png")
        if paid_b64:
            return f"""
            <div style="text-align:center;margin-top:16px;">
                <img src='data:image/png;base64,{paid_b64}' width='160' style='opacity:0.5;transform:rotate(-15deg);'>
            </div>"""
        else:
            return """
            <div style="text-align:center;margin-top:16px;padding:10px;background:#f0fff4;border-radius:8px;border:1px solid #b7ebc8;">
                <span style="font-size:22px;">✅</span>
                <div style="font-size:13px;font-weight:700;color:#2d7a47;margin-top:4px;">FULLY PAID</div>
            </div>"""

def get_bank_terms():
    return f"""
    <div style="background:#f4f7fb;border-radius:6px;padding:10px 12px;margin-bottom:8px;border-left:3px solid #1a3c5e;">
        <b style="color:#1a3c5e;">🏦 Bank Details</b><br>
        Account Name: {BANK_HOLDER}<br>
        A/C No: {BANK_ACCOUNT}<br>
        IFSC: {BANK_IFSC}<br>
        Bank: {BANK_NAME}
    </div>
    <div style="background:#fff8f0;border-radius:6px;padding:10px 12px;border-left:3px solid #ff8c00;">
        <b style="color:#c06000;">📋 Terms & Conditions</b><br>
        1. Invoice shows current market rate.<br>
        2. Goods once sold cannot be returned.<br>
        3. All disputes subject to ramanathapuram jurisdiction.
    </div>"""

# ===================== REGULAR INVOICE =====================
def generate_invoice_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:70px;'>" if logo_b64 else ""
    words = number_to_words(int(data["total"])) + " Rupees Only"
    bill_type = data.get("bill_type", "Invoice").upper()
    badge_color = "#ff8c00" if bill_type == "ESTIMATE" else "#1a3c5e"

    watermark = ""
    if data.get("balance", 0) <= 0 and bill_type != "ESTIMATE":
        watermark = """<div style="position:fixed;top:50%;left:50%;transform:translate(-50%,-50%) rotate(-30deg);font-size:100px;color:rgba(0,180,0,0.07);font-weight:900;z-index:0;pointer-events:none;">PAID</div>"""
    elif bill_type == "ESTIMATE":
        watermark = """<div style="position:fixed;top:50%;left:50%;transform:translate(-50%,-50%) rotate(-30deg);font-size:80px;color:rgba(255,140,0,0.08);font-weight:900;z-index:0;pointer-events:none;">ESTIMATE</div>"""

    rows = ""
    for i, item in enumerate(data["items"], 1):
        discount = item.get("discount", 0)
        net_amt = round(item["amount"], 2)
        gst_rate = item.get("gst_rate", 18)
        rows += f"""
        <tr style="{'background:#fafafa' if i%2==0 else ''}">
            <td style="text-align:center;padding:6px 4px;">{i}</td>
            <td style="text-align:left;padding:6px 8px;font-weight:500;">{item['name']}</td>
            <td style="text-align:center;padding:6px 4px;">{item['hsn']}</td>
            <td style="text-align:center;padding:6px 4px;">{item['qty']} {item.get('unit','Nos')}</td>
            <td style="text-align:right;padding:6px 8px;">₹{item['rate']:.2f}</td>
            <td style="text-align:center;padding:6px 4px;color:#e05c00;">{discount}%</td>
            <td style="text-align:center;padding:6px 4px;">{gst_rate}%</td>
            <td style="text-align:right;padding:6px 8px;font-weight:600;">₹{net_amt:.2f}</td>
        </tr>"""

    cust_gst = f"<br><b>GSTIN:</b> {data['customer_gst']}" if data.get("customer_gst","").strip() else ""
    cust_addr = f"<br>{data['address']}" if data.get("address","").strip() else ""
    notes_html = f"""<div style="margin-top:14px;padding:10px 14px;background:#fffbf0;border-left:3px solid #f0a500;border-radius:4px;">
        <b style="font-size:10px;color:#b07d00;">📝 NOTES</b><br>
        <span style="font-size:10.5px;color:#555;">{data['notes']}</span></div>""" if data.get("notes","").strip() else ""

    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{get_common_styles(badge_color)}</style></head><body>
{watermark}
<button class="no-print" onclick="window.print()">🖨️ Print / Save PDF</button>
<div class="a4-page">
    <div class="header">
        <div style="display:flex;gap:12px;align-items:center;">
            {logo_tag}
            <div>
                <div class="company-name">{SHOP_NAME}</div>
                <div class="company-sub">📍 {SHOP_ADDRESS}<br>📞 {SHOP_PHONE} &nbsp;|&nbsp; ✉ {SHOP_EMAIL}<br><b>GSTIN:</b> {SHOP_GST}</div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="invoice-badge">{bill_type}</div>
            <div class="invoice-meta"><span class="invoice-no">{data['invoice_no']}</span><br>📅 {data['date']}</div>
        </div>
    </div>
    <div class="bill-box">
        <div class="bill-label">Bill To</div>
        <div class="bill-name">{data['customer']}</div>
        <div class="bill-detail">📞 {data['phone']}{cust_addr}{cust_gst}</div>
    </div>
    <table class="items-table">
        <thead><tr>
            <th style="text-align:center;">#</th>
            <th style="text-align:left;padding-left:8px;">Description</th>
            <th>HSN</th><th>Qty</th>
            <th style="text-align:right;padding-right:8px;">Rate</th>
            <th>Disc%</th><th>GST%</th>
            <th style="text-align:right;padding-right:8px;">Amount</th>
        </tr></thead>
        <tbody>{rows}</tbody>
    </table>
    <div class="words-box">💰 {words}</div>
    <div style="display:flex;gap:14px;">
        <div style="flex:1;font-size:9.5px;color:#555;line-height:1.8;">
            {get_bank_terms()}
            {get_payment_section(data)}
        </div>
        <div>
            <table class="summary-table">
                <tr><td>Taxable</td><td>₹{data['taxable']:.2f}</td></tr>
                <tr><td>CGST</td><td>₹{data['cgst']:.2f}</td></tr>
                <tr><td>SGST</td><td>₹{data['sgst']:.2f}</td></tr>
                <tr class="summary-total"><td>GRAND TOTAL</td><td>₹{data['total']:.2f}</td></tr>
                <tr><td>Paid</td><td>₹{data.get('paid',0):.2f}</td></tr>
                <tr style="{'color:#c0392b;font-weight:700;' if data.get('balance',0)>0 else ''}">
                    <td>Balance</td><td>₹{data.get('balance',0):.2f}</td></tr>
            </table>
        </div>
    </div>
    {notes_html}
    <div class="footer">
        <div class="sig-line">Customer Signature</div>
        <div style="font-size:9px;color:#aaa;text-align:center;">Computer generated invoice.</div>
        <div><div style="font-size:9.5px;color:#1a3c5e;font-weight:600;">For {SHOP_NAME}</div>
        <div class="sig-line">Authorized Signatory</div></div>
    </div>
</div></body></html>"""

# ===================== TMT INVOICE =====================
def generate_tmt_invoice_html(data):
    logo_b64 = get_base64("logo.png")
    logo_tag = f"<img src='data:image/png;base64,{logo_b64}' style='height:70px;'>" if logo_b64 else ""
    words = number_to_words(int(data["total"])) + " Rupees Only"

    watermark = ""
    if data.get("balance", 0) <= 0:
        watermark = """<div style="position:fixed;top:50%;left:50%;transform:translate(-50%,-50%) rotate(-30deg);font-size:100px;color:rgba(0,180,0,0.07);font-weight:900;z-index:0;pointer-events:none;">PAID</div>"""

    rows = ""
    for i, item in enumerate(data["items"], 1):
        brand = item.get('brand', '')
        mm = item['mm']
        hsn = item.get('hsn', '72141000')
        pcs = item.get('pcs', item.get('qty', 1))
        wpc = item.get('weight_per_pc', 0)
        tw = item.get('total_weight', 0)
        rate_display = f"₹{item.get('rate_kg', item.get('rate_pc', 0)):.2f}"
        rate_label = "/kg" if item.get('rate_type') == 'weight_based' else "/pc"
        amt = item['amount']

        rows += f"""
        <tr style="{'background:#fafafa' if i%2==0 else ''}">
            <td style="text-align:center;padding:6px 4px;">{i}</td>
            <td style="text-align:center;padding:6px 6px;font-weight:700;color:#1a3c5e;">{brand}</td>
            <td style="text-align:center;padding:6px 4px;font-weight:700;color:#b8360a;">{mm}</td>
            <td style="text-align:center;padding:6px 4px;color:#666;">{hsn}</td>
            <td style="text-align:center;padding:6px 4px;">{pcs}</td>
            <td style="text-align:center;padding:6px 4px;">{wpc} kg</td>
            <td style="text-align:center;padding:6px 4px;font-weight:600;">{tw} kg</td>
            <td style="text-align:right;padding:6px 8px;">{rate_display}{rate_label}</td>
            <td style="text-align:right;padding:6px 8px;font-weight:600;">₹{amt:.2f}</td>
        </tr>"""

    cust_gst = f"<br><b>GSTIN:</b> {data['customer_gst']}" if data.get("customer_gst","").strip() else ""
    cust_addr = f"<br>{data['address']}" if data.get("address","").strip() else ""
    notes_html = f"""<div style="margin-top:14px;padding:10px 14px;background:#fffbf0;border-left:3px solid #f0a500;border-radius:4px;">
        <b style="font-size:10px;color:#b07d00;">📝 NOTES</b><br>
        <span style="font-size:10.5px;">{data['notes']}</span></div>""" if data.get("notes","").strip() else ""

    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<style>{get_common_styles('#b8360a')}</style></head><body>
{watermark}
<button class="no-print" onclick="window.print()">🖨️ Print / Save PDF</button>
<div class="a4-page">
    <div class="header">
        <div style="display:flex;gap:12px;align-items:center;">
            {logo_tag}
            <div>
                <div class="company-name">{SHOP_NAME}</div>
                <div class="company-sub">📍 {SHOP_ADDRESS}<br>📞 {SHOP_PHONE} &nbsp;|&nbsp; ✉ {SHOP_EMAIL}<br><b>GSTIN:</b> {SHOP_GST}</div>
            </div>
        </div>
        <div style="text-align:right;">
            <div class="invoice-badge">TMT INVOICE</div>
            <div class="invoice-meta"><span class="invoice-no">{data['invoice_no']}</span><br>📅 {data['date']}</div>
        </div>
    </div>
    <div class="bill-box">
        <div class="bill-label">Bill To</div>
        <div class="bill-name">{data['customer']}</div>
        <div class="bill-detail">📞 {data['phone']}{cust_addr}{cust_gst}</div>
    </div>
    <table class="items-table">
        <thead><tr>
            <th>#</th>
            <th>Brand</th>
            <th>MM Size</th>
            <th>HSN</th>
            <th>Pieces</th>
            <th>Wt/Pc (kg)</th>
            <th>Total Wt (kg)</th>
            <th style="text-align:right;padding-right:8px;">Rate</th>
            <th style="text-align:right;padding-right:8px;">Amount</th>
        </tr></thead>
        <tbody>{rows}</tbody>
    </table>
    <div class="words-box">💰 {words}</div>
    <div style="display:flex;gap:14px;">
        <div style="flex:1;font-size:9.5px;color:#555;line-height:1.8;">
            {get_bank_terms()}
            {get_payment_section(data)}
        </div>
        <div>
            <table class="summary-table">
                <tr style="background:#fff3e0;font-weight:700;color:#b8360a;">
                    <td>📦 Total Weight</td><td>{data['grand_weight']} kg</td></tr>
                <tr><td>Taxable</td><td>₹{data['taxable']:.2f}</td></tr>
                <tr><td>CGST (9%)</td><td>₹{data['cgst']:.2f}</td></tr>
                <tr><td>SGST (9%)</td><td>₹{data['sgst']:.2f}</td></tr>
                <tr class="summary-total"><td>GRAND TOTAL</td><td>₹{data['total']:.2f}</td></tr>
                <tr><td>Paid</td><td>₹{data.get('paid',0):.2f}</td></tr>
                <tr style="{'color:#c0392b;font-weight:700;' if data.get('balance',0)>0 else ''}">
                    <td>Balance</td><td>₹{data.get('balance',0):.2f}</td></tr>
            </table>
        </div>
    </div>
    {notes_html}
    <div class="footer">
        <div class="sig-line">Customer Signature</div>
        <div style="font-size:9px;color:#aaa;text-align:center;">Computer generated invoice.</div>
        <div><div style="font-size:9.5px;color:#1a3c5e;font-weight:600;">For {SHOP_NAME}</div>
        <div class="sig-line">Authorized Signatory</div></div>
    </div>
</div></body></html>"""