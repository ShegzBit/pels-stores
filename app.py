import os
from flask import Flask, g, session
from config import Config
from extensions import db, mail
from models import User

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ensure instance and upload folders
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.instance_path, 'sent_emails'), exist_ok=True)

    db.init_app(app)
    mail.init_app(app)

    # context processor for current user and cart count
    @app.context_processor
    def inject_user():
        from utils import get_current_user, get_cart_count
        user = get_current_user()
        try:
            count = get_cart_count()
        except:
            count = 0
        # categories for sidebar
        from models import Category
        try:
            categories = Category.query.order_by(Category.display_order, Category.name).all()
        except:
            categories = []
        return dict(current_user=user, cart_count=count, sidebar_categories=categories)

    @app.before_request
    def load_user():
        g.user = None
        uid = session.get('user_id')
        if uid:
            g.user = User.query.get(uid)

    # register blueprints
    from routes.public import bp as public_bp
    from routes.auth import bp as auth_bp
    from routes.cart import bp as cart_bp
    from routes.checkout import bp as checkout_bp
    from routes.admin import bp as admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(checkout_bp)
    app.register_blueprint(admin_bp)

    @app.route('/health')
    def health():
        return {'status': 'ok'}

    # simple error page instead of blank/black screen
    @app.errorhandler(500)
    def handle_500(e):
        return f"<h1 style='color:#8802c2'>Pels Stores — Internal Error</h1><pre>{e}</pre><p>Check terminal logs. Try <a href='/health'>/health</a></p>", 500

    with app.app_context():
        try:
            db.create_all()
        except Exception as ex:
            app.logger.error(f"db.create_all failed: {ex}")

    return app

if __name__ == '__main__':
    import sys
    # Use 127.0.0.1 by default for WSL/browser compatibility; allow PORT env
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', '5000'))
    use_reload = os.environ.get('USE_RELOADER', 'false').lower() in ('1','true','yes')
    # debug on but reloader off by default to avoid "black loading" fork hang on Windows/WSL
    debug = os.environ.get('FLASK_DEBUG', 'true').lower() in ('1','true','yes')
    app = create_app()
    print(f" * Pels Stores starting on http://{host}:{port}  (debug={debug}, reloader={use_reload})", file=sys.stderr)
    print(f" * Use .venv/bin/python app.py  (system 'python' may lack deps)", file=sys.stderr)
    try:
        app.run(debug=debug, host=host, port=port, use_reloader=use_reload)
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"Port {port} busy — try PORT=5001 .venv/bin/python app.py", file=sys.stderr)
        raise
