from flask import Blueprint, render_template, request, abort
from models import Product, Category
from utils import get_potw_product
from extensions import db
from sqlalchemy import or_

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

