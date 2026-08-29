from flask import Blueprint, render_template, request, abort, redirect, url_for, flash, session
from models import Product, Category, ProductInquiry
from utils import get_potw_product, get_current_user
from extensions import db
from sqlalchemy import or_
import re

bp = Blueprint('public', __name__)

@bp.route('/')
def index():
    q = request.args.get('q', '').strip()
    category_slug = request.args.get('category', '').strip()
    sort = request.args.get('sort', '').strip()
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    page = request.args.get('page', 1, type=int)

    query = Product.query

    if q:
        like = f"%{q}%"
        query = query.filter(or_(Product.name.ilike(like), Product.description.ilike(like)))

    if category_slug and category_slug != 'all':
        cat = Category.query.filter_by(slug=category_slug).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
        else:
            query = query.filter(db.text('1=0'))

    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    # sorting
    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort == 'newest':
        query = query.order_by(Product.created_at.desc())
    elif sort == 'discount':
        query = query.order_by(Product.discount_percent.desc())
    else:
        query = query.order_by(Product.created_at.desc())

    pagination = query.paginate(page=page, per_page=12, error_out=False)
    products = pagination.items

    potw = get_potw_product()
    # exclude potw from grid if present and not filtered?
    # Keep potw separate, grid shows all; but if potw in list, show it still? We'll keep grid as is.
    # Alternatively exclude to avoid duplicate hero.
    categories = Category.query.order_by(Category.display_order).all()

    return render_template('index.html', products=products, pagination=pagination, potw=potw,
                           categories=categories, q=q, category_slug=category_slug,
                           sort=sort, min_price=min_price, max_price=max_price)

@bp.route('/product/<slug>')
def product_detail(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    related = Product.query.filter(Product.category_id==product.category_id, Product.id!=product.id).limit(4).all()
    return render_template('product_detail.html', product=product, related=related)

@bp.route('/product/<slug>/inquire', methods=['POST'])
def product_inquire(slug):
    product = Product.query.filter_by(slug=slug).first_or_404()
    # honeypot
    if request.form.get('_hp'):
        flash('Your question was sent — we’ll reply soon.', 'success')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    # simple rate limit: 60s per session
    import time
    last = session.get('last_inquiry_at', 0)
    now = time.time()
    if now - last < 60:
        flash('Please wait a moment before sending another question.', 'warning')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    whatsapp = request.form.get('whatsapp', '').strip()
    question = request.form.get('question', '').strip()
    user = get_current_user()
    # auto-fill if logged in and blank
    if user:
        if not name:
            name = user.name
        if not email:
            email = (user.email or '').lower()
        if not whatsapp and getattr(user, 'phone', None):
            whatsapp = user.phone
    # validation
    if not name or len(name) < 2 or len(name) > 120:
        flash('Please enter your name (2–120 characters).', 'danger')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    if not question or len(question) < 10:
        flash('Please write a question of at least 10 characters.', 'danger')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    if len(question) > 2000:
        flash('Question is too long (max 2000 characters).', 'danger')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    if not email and not whatsapp:
        flash('Please provide either an email or a WhatsApp number so we can reply.', 'danger')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    if email and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
        flash('Please provide a valid email address.', 'danger')
        return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    if whatsapp:
        digits = re.sub(r'[^\d+]', '', whatsapp)
        # keep original but validate digits length
        bare = re.sub(r'\D', '', digits)
        if len(bare) < 7 or len(bare) > 15:
            flash('Please provide a valid WhatsApp number (7–15 digits).', 'danger')
            return redirect(url_for('public.product_detail', slug=slug) + '#inquire')
    # normalize empty to None
    email = email or None
    whatsapp = whatsapp or None
    inquiry = ProductInquiry(
        product_id=product.id,
        user_id=user.id if user else None,
        name=name[:120],
        email=email,
        whatsapp=whatsapp,
        question=question[:2000],
        is_read=False
    )
    db.session.add(inquiry)
    db.session.commit()
    session['last_inquiry_at'] = now
    # send email to shop owner (stub + real if configured)
    try:
        from email_service import send_inquiry_email
        send_inquiry_email(inquiry)
    except Exception:
        pass
    flash('Your question was sent — we’ll reply via email or WhatsApp soon.', 'success')
    return redirect(url_for('public.product_detail', slug=slug) + '#inquire')

@bp.route('/category/<slug>')
def category_view(slug):
    cat = Category.query.filter_by(slug=slug).first_or_404()
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', '')
    query = Product.query.filter_by(category_id=cat.id)
    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    else:
        query = query.order_by(Product.created_at.desc())
    pagination = query.paginate(page=page, per_page=12, error_out=False)
    potw = get_potw_product()
    return render_template('index.html', products=pagination.items, pagination=pagination, potw=potw,
                           categories=Category.query.order_by(Category.display_order).all(),
                           category_slug=slug, q='', sort=sort)

