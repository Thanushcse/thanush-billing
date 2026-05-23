from flask import Flask, redirect, url_for, session
from datetime import timedelta
from models.db import create_tables
from routes.auth import auth
from routes.billing import billing
from routes.tmt import tmt
from routes.main import main
import os
from routes.godown_route import godown
from routes.pending_route import pending 
from routes.tractor_route import tractor
from routes.estimator_route import estimator
from routes.mini_bill_route import mini_bill
from routes.tractor_maint_route import tractor_maint


app = Flask(__name__)
app.secret_key = "thanush-traders-secret-2026-xK9mP"
app.permanent_session_lifetime = timedelta(hours=8)

# ===================== REGISTER BLUEPRINTS =====================
app.register_blueprint(auth)
app.register_blueprint(billing)
app.register_blueprint(tmt)
app.register_blueprint(main)
app.register_blueprint(godown)
app.register_blueprint(pending)
app.register_blueprint(tractor)
app.register_blueprint(estimator)
app.register_blueprint(mini_bill)
app.register_blueprint(tractor_maint)

# ===================== ROOT REDIRECT =====================
@app.route("/")
def index():
    if "user" in session:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))

# ===================== CONTEXT PROCESSOR =====================
@app.context_processor
def inject_low_stock():
    try:
        from models.db import connect
        conn = connect()
        low = conn.execute("SELECT COUNT(*) as c FROM products WHERE stock < 5").fetchone()
        conn.close()
        return {"low_stock_count": low["c"] if low else 0}
    except:
        return {"low_stock_count": 0}

@app.route('/static/sw.js')
def sw():
    return app.send_static_file('sw.js'), 200, {
        'Content-Type': 'application/javascript'
    }    

# ===================== INIT =====================
if __name__ == "__main__":
    create_tables()

    print("\n" + "="*50)
    print("🧾 THANUSH TRADERS — BILLING SYSTEM")
    print("="*50)
    print("🌐 Open: http://localhost:5000")
    print("👤 Username: admin")
    print("🔑 Password: admin123")
    print("="*50 + "\n")

    import os
    port = int(os.environ.get("PORT", 5000))

    app.run(host="0.0.0.0", port=port, debug=False)