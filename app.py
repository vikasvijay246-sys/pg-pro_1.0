"""
app.py — PG Manager Pro — Main Entry Point
Flask + SocketIO application factory
"""

import os
from flask import Flask, render_template, send_from_directory
from config import get_config
from extensions import db, jwt, socketio, bcrypt, cors


def create_app():
    app = Flask(__name__)
    cfg = get_config()
    app.config.from_object(cfg)

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # ── Init extensions ──────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})
    socketio.init_app(
        app,
        cors_allowed_origins="*",
        async_mode="threading",    # Python 3.13 safe (no eventlet)
        logger=False,
        engineio_logger=False
    )

    # ── Register blueprints ───────────────────────────────
    from api.auth     import auth_bp
    from api.tenants  import tenants_bp
    from api.payments import payments_bp
    from api.chat     import chat_bp
    from api.misc     import notif_bp, files_bp, settings_bp
    from api.social   import social_bp
    from api.phase3   import p3_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tenants_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(notif_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(p3_bp)

    # ── Register SocketIO event handlers ─────────────────
    with app.app_context():
        import sockets.chat_socket
        import sockets.social_socket

    # ── Frontend routes ────────────────────────────────────
    @app.route("/")
    @app.route("/<path:path>")
    def index(path=""):
        return render_template("index.html")

    @app.route("/static/uploads/<filename>")
    def serve_upload(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # ── JWT error handlers ─────────────────────────────────
    @jwt.unauthorized_loader
    def unauth(reason):
        return {"error": "Token required", "reason": reason}, 401

    @jwt.expired_token_loader
    def expired(header, payload):
        return {"error": "Token expired"}, 401

    # ── DB init ─────────────────────────────────────────────
    with app.app_context():
        db.create_all()
        _seed_demo_data()

    return app


def _seed_demo_data():
    """Create a demo owner account if DB is empty."""
    from db_models import User, UserSettings, Room
    from extensions import bcrypt as _bcrypt

    if User.query.first():
        return   # Already has data

    print("🌱  Seeding demo data...")

    # Demo owner
    owner = User(
        name="PG Owner",
        phone="9999900000",
        password_hash=_bcrypt.generate_password_hash("owner123").decode(),
        role="owner"
    )
    db.session.add(owner)
    db.session.flush()
    db.session.add(UserSettings(user_id=owner.id))

    # Demo rooms
    for i in range(1, 11):
        db.session.add(Room(
            room_number=str(100 + i),
            floor="1" if i <= 5 else "2",
            capacity=2,
            rent_price=5000 + (i * 100)
        ))

    db.session.commit()
    print("✅  Demo owner created: phone=9999900000, password=owner123")
    print("✅  10 demo rooms created (101–110)")


# ── Run ─────────────────────────────────────────────────────
app = create_app()

if __name__ == "__main__":
    print("\n🏠  PG Manager Pro starting...")
    print("📱  Open http://localhost:5000 on your phone (same WiFi)\n")
    socketio.run(app, debug=True, host="0.0.0.0", port=5000,
                 allow_unsafe_werkzeug=True)
