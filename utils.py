import os
import re
import uuid
from functools import wraps
from datetime import datetime, timezone
from flask import session, redirect, url_for, flash, request, g
from werkzeug.utils import secure_filename
from extensions import db
from models import User, Product, OrderItem
from sqlalchemy import func

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-') or 'item'

def unique_slug(base, model, field='slug'):
    slug = slugify(base)
    original = slug
    i = 1
    while model.query.filter_by(**{field: slug}).first():
        slug = f"{original}-{i}"
        i += 1
    return slug

def save_image(file, upload_folder):
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower()
        new_name = f"{uuid.uuid4().hex}.{ext}"
        os.makedirs(upload_folder, exist_ok=True)
        path = os.path.join(upload_folder, new_name)
        file.save(path)
        return new_name
    return None

def get_current_user():
    uid = session.get('user_id')
    if uid:
        return User.query.get(uid)
    return None

def login_user(user):
    session['user_id'] = user.id
    session.permanent = True

def logout_user():
    session.pop('user_id', None)

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get('user_id'):
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login', next=request.path))
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user or not user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrapper

def get_cart_count():
    try:
        user = get_current_user()
        if user:
            from models import CartItem
            total = db.session.query(func.sum(CartItem.quantity)).filter_by(user_id=user.id).scalar()
            return int(total or 0)
        else:
            cart = session.get('guest_cart', {})
            return sum(cart.values()) if isinstance(cart, dict) else 0
    except Exception:
        # never block page render if cart query fails
        return 0

def get_potw_product():
    """Automated POTW by revenue (sum qty*price) with admin override. Never hangs page."""
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        # check override
        override = Product.query.filter_by(is_potw_override=True).first()
        if override:
            if override.potw_override_until is None or (override.potw_override_until and override.potw_override_until > now):
                return override
            # override expired, clear it
            if override.potw_override_until and override.potw_override_until <= now:
                try:
                    override.is_potw_override = False
                    override.potw_override_until = None
                    db.session.commit()
                except Exception:
                    db.session.rollback()
        # automated: most revenue
        from models import Order
        sales = db.session.query(
            OrderItem.product_id,
            func.sum(OrderItem.quantity * OrderItem.unit_price).label('revenue'),
            func.sum(OrderItem.quantity).label('qty')
        ).join(Order, OrderItem.order_id == Order.id).filter(Order.status != 'cancelled').group_by(OrderItem.product_id).subquery()

        best = db.session.query(Product).outerjoin(sales, Product.id == sales.c.product_id).order_by(
            sales.c.revenue.desc().nullslast(),
            sales.c.qty.desc().nullslast(),
            Product.price.desc()
        ).first()
        if best:
            return best
        return Product.query.order_by(Product.created_at.desc()).first()
    except Exception:
        # fallback: never break page if POTW query fails (e.g., DB locked, no table)
        try:
            return Product.query.order_by(Product.created_at.desc()).first()
        except Exception:
            return None

def get_guest_cart_items():
    cart = session.get('guest_cart', {})
    if not cart:
        return []
    products = Product.query.filter(Product.id.in_([int(k) for k in cart.keys()])).all()
    prod_map = {str(p.id): p for p in products}
    items = []
    for pid, qty in cart.items():
        p = prod_map.get(str(pid))
        if p:
            items.append({'product': p, 'quantity': qty, 'line_total': p.effective_price() * qty})
    return items

def get_user_cart_items(user):
    from models import CartItem
    items = CartItem.query.filter_by(user_id=user.id).all()
    result = []
    for ci in items:
        result.append({'cart_item': ci, 'product': ci.product, 'quantity': ci.quantity, 'line_total': ci.product.effective_price() * ci.quantity})
    return result

def merge_guest_cart_to_user(user):
    guest_cart = session.get('guest_cart', {})
    if not guest_cart:
        return
    from models import CartItem
    for pid_str, qty in guest_cart.items():
        pid = int(pid_str)
        existing = CartItem.query.filter_by(user_id=user.id, product_id=pid).first()
        if existing:
            existing.quantity += qty
        else:
            db.session.add(CartItem(user_id=user.id, product_id=pid, quantity=qty))
    db.session.commit()
    session.pop('guest_cart', None)
