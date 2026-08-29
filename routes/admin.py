import os
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from models import Product, Category, Order, User, ProductSpec, ProductImage, ProductInquiry
from extensions import db
from utils import admin_required, slugify, unique_slug, save_image
from sqlalchemy import func

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.before_request
def require_admin():
    from utils import get_current_user
    user = get_current_user()
    if not user or not user.is_admin:
        flash('Admin access required.', 'danger')
        return redirect(url_for('auth.login', next=request.path))

@bp.route('/')
def dashboard():
    total_products = Product.query.count()
    total_orders = Order.query.count()
    pending_orders = Order.query.filter_by(status='pending').count()
    low_stock = Product.query.filter(Product.stock_quantity <= 5).count()
    total_users = User.query.filter_by(is_admin=False).count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    total_inquiries = ProductInquiry.query.count()
    unread_inquiries = ProductInquiry.query.filter_by(is_read=False, is_archived=False).count()
    recent_inquiries = ProductInquiry.query.order_by(ProductInquiry.created_at.desc()).limit(5).all()
    categories = Category.query.all()
    return render_template('admin/dashboard.html', total_products=total_products, total_orders=total_orders,
                           pending_orders=pending_orders, low_stock=low_stock, total_users=total_users,
                           recent_orders=recent_orders, categories=categories,
                           total_inquiries=total_inquiries, unread_inquiries=unread_inquiries, recent_inquiries=recent_inquiries)

@bp.route('/products')
def products():
    q = request.args.get('q', '')
    query = Product.query
    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))
    products = query.order_by(Product.created_at.desc()).all()
    categories = Category.query.order_by(Category.display_order).all()
    return render_template('admin/products.html', products=products, categories=categories, q=q)

@bp.route('/products/new', methods=['GET', 'POST'])
def new_product():
    categories = Category.query.order_by(Category.display_order).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        price = request.form.get('price', type=float)
        category_id = request.form.get('category_id', type=int)
        stock = request.form.get('stock_quantity', type=int) or 0
        discount = request.form.get('discount_percent', type=float) or 0
        discount_expiry = request.form.get('discount_expiry')
        description = request.form.get('description', '').strip()
        details = request.form.get('details', '').strip()

        if not name or price is None or not category_id:
            flash('Name, price and category are required.', 'danger')
            return render_template('admin/product_form.html', categories=categories)

        # validate category
        cat = Category.query.get(category_id)
        if not cat:
            flash('Invalid category.', 'danger')
            return render_template('admin/product_form.html', categories=categories)

        slug = unique_slug(name, Product)
        expiry_dt = None
        if discount_expiry:
            try:
                expiry_dt = datetime.fromisoformat(discount_expiry)
            except:
                expiry_dt = None

        product = Product(
            name=name, slug=slug, category_id=category_id,
            price=price, stock_quantity=stock,
            discount_percent=discount, discount_expiry=expiry_dt,
            description=description, details=details
        )
        db.session.add(product)
        db.session.flush()

        # specs (key0,value0 ... expect keys from form)
        for key in request.form:
            if key.startswith('spec_key_'):
                idx = key.split('_')[-1]
                skey = request.form.get(key, '').strip()
                svalue = request.form.get(f'spec_value_{idx}', '').strip()
                if skey and svalue:
                    db.session.add(ProductSpec(product_id=product.id, key=skey, value=svalue))

        # images
        upload_folder = current_app.config['UPLOAD_FOLDER']
        for i in range(5):
            file = request.files.get(f'image_{i}')
            if file and file.filename:
                filename = save_image(file, upload_folder)
                if filename:
                    db.session.add(ProductImage(product_id=product.id, filename=filename, is_primary=(i==0), sort_order=i))

        db.session.commit()
        flash(f'Product {name} created.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/product_form.html', categories=categories, product=None)

@bp.route('/products/<int:pid>/edit', methods=['GET', 'POST'])
def edit_product(pid):
    product = Product.query.get_or_404(pid)
    categories = Category.query.order_by(Category.display_order).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        price = request.form.get('price', type=float)
        category_id = request.form.get('category_id', type=int)
        stock = request.form.get('stock_quantity', type=int)
        discount = request.form.get('discount_percent', type=float) or 0
        discount_expiry = request.form.get('discount_expiry')
        description = request.form.get('description', '').strip()
        details = request.form.get('details', '').strip()
        is_potw = request.form.get('is_potw_override') == 'on'
        potw_until = request.form.get('potw_override_until')

        if not name or price is None:
            flash('Name and price required.', 'danger')
            return render_template('admin/product_form.html', categories=categories, product=product)

        product.name = name
        product.price = price
        if category_id:
            product.category_id = category_id
        if stock is not None:
            product.stock_quantity = stock
        product.discount_percent = discount
        if discount_expiry:
            try:
                product.discount_expiry = datetime.fromisoformat(discount_expiry)
            except:
                product.discount_expiry = None
        else:
            product.discount_expiry = None
        product.description = description
        product.details = details

        # POTW override handling: if checked, set this product as override and clear others
        if is_potw:
            # clear previous overrides
            for p in Product.query.filter(Product.is_potw_override==True, Product.id != product.id).all():
                p.is_potw_override = False
                p.potw_override_until = None
            product.is_potw_override = True
            if potw_until:
                try:
                    product.potw_override_until = datetime.fromisoformat(potw_until)
                except:
                    product.potw_override_until = None
            else:
                product.potw_override_until = None
        else:
            product.is_potw_override = False
            product.potw_override_until = None

        # update specs: delete existing and recreate
        ProductSpec.query.filter_by(product_id=product.id).delete()
        for key in request.form:
            if key.startswith('spec_key_'):
                idx = key.split('_')[-1]
                skey = request.form.get(key, '').strip()
                svalue = request.form.get(f'spec_value_{idx}', '').strip()
                if skey and svalue:
                    db.session.add(ProductSpec(product_id=product.id, key=skey, value=svalue))

        # handle image deletes
        for key in request.form:
            if key.startswith('delete_image_'):
                img_id = int(key.split('_')[-1])
                img = ProductImage.query.get(img_id)
                if img and img.product_id == product.id:
                    # remove file
                    try:
                        os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename))
                    except: pass
                    db.session.delete(img)

        # handle new images
        upload_folder = current_app.config['UPLOAD_FOLDER']
        for i in range(5):
            file = request.files.get(f'image_{i}')
            if file and file.filename:
                filename = save_image(file, upload_folder)
                if filename:
                    has_primary = any(im.is_primary for im in product.images)
                    db.session.add(ProductImage(product_id=product.id, filename=filename, is_primary=not has_primary and i==0, sort_order=len(product.images)+i))

        db.session.commit()
        flash(f'Product {product.name} updated.', 'success')
        return redirect(url_for('admin.products'))

    return render_template('admin/product_form.html', categories=categories, product=product)

@bp.route('/products/<int:pid>/delete', methods=['POST'])
def delete_product(pid):
    product = Product.query.get_or_404(pid)
    # delete images files
    for img in product.images:
        try:
            os.remove(os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename))
        except: pass
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted.', 'info')
    return redirect(url_for('admin.products'))

@bp.route('/products/<int:pid>/toggle-stock', methods=['POST'])
def toggle_stock(pid):
    product = Product.query.get_or_404(pid)
    if product.stock_quantity > 0:
        product.stock_quantity = 0
    else:
        product.stock_quantity = 10
    db.session.commit()
    flash(f'{product.name} stock toggled.', 'info')
    return redirect(url_for('admin.products'))

@bp.route('/categories', methods=['GET', 'POST'])
def categories():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'create':
            name = request.form.get('name', '').strip()
            if not name:
                flash('Category name required.', 'danger')
            elif Category.query.filter_by(name=name).first():
                flash('Category already exists.', 'danger')
            else:
                slug = unique_slug(name, Category)
                # determine display order
                max_order = db.session.query(func.max(Category.display_order)).scalar() or 0
                cat = Category(name=name, slug=slug, display_order=max_order+1)
                db.session.add(cat)
                db.session.commit()
                flash(f'Category {name} created.', 'success')
        elif action == 'delete':
            cid = request.form.get('category_id', type=int)
            cat = Category.query.get(cid)
            if cat:
                if Product.query.filter_by(category_id=cat.id).first():
                    flash('Cannot delete category with products. Reassign products first.', 'danger')
                else:
                    db.session.delete(cat)
                    db.session.commit()
                    flash('Category deleted.', 'info')
        elif action == 'rename':
            cid = request.form.get('category_id', type=int)
            new_name = request.form.get('new_name', '').strip()
            cat = Category.query.get(cid)
            if cat and new_name:
                if Category.query.filter(Category.name==new_name, Category.id!=cat.id).first():
                    flash('Name already taken.', 'danger')
                else:
                    cat.name = new_name
                    cat.slug = unique_slug(new_name, Category)
                    db.session.commit()
                    flash('Category renamed.', 'success')
        return redirect(url_for('admin.categories'))

    cats = Category.query.order_by(Category.display_order).all()
    return render_template('admin/categories.html', categories=cats)

@bp.route('/orders')
def orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)

@bp.route('/orders/<int:oid>')
def order_detail(oid):
    order = Order.query.get_or_404(oid)
    return render_template('order_detail.html', order=order, is_admin_view=True)

@bp.route('/orders/<int:oid>/status', methods=['POST'])
def update_order_status(oid):
    order = Order.query.get_or_404(oid)
    status = request.form.get('status')
    if status in ('pending', 'confirmed', 'shipped', 'cancelled'):
        order.status = status
        db.session.commit()
        flash(f'Order #{oid} status updated to {status}.', 'success')
    return redirect(url_for('admin.order_detail', oid=oid))

@bp.route('/users', methods=['GET', 'POST'])
def users():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        is_admin = request.form.get('is_admin') == 'on'
        if not name or not email or not password:
            flash('All fields required to create admin.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already exists.', 'danger')
        else:
            u = User(name=name, email=email, is_admin=is_admin)
            u.set_password(password)
            db.session.add(u)
            db.session.commit()
            flash(f'User {email} created (admin={is_admin}).', 'success')
        return redirect(url_for('admin.users'))

    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users)

@bp.route('/users/<int:uid>/delete', methods=['POST'])
def delete_user(uid):
    from utils import get_current_user
    cur = get_current_user()
    if cur.id == uid:
        flash('Cannot delete yourself.', 'danger')
        return redirect(url_for('admin.users'))
    u = User.query.get_or_404(uid)
    db.session.delete(u)
    db.session.commit()
    flash('User deleted.', 'info')
    return redirect(url_for('admin.users'))

# ---------- Inquiries ----------
@bp.route('/inquiries')
def inquiries():
    q = request.args.get('q', '').strip()
    status = request.args.get('status', 'all')  # all, unread, read, archived
    query = ProductInquiry.query
    if status == 'unread':
        query = query.filter_by(is_read=False, is_archived=False)
    elif status == 'read':
        query = query.filter_by(is_read=True, is_archived=False)
    elif status == 'archived':
        query = query.filter_by(is_archived=True)
    else:
        # default all but archived filter? show non-archived first unless explicitly archived
        if status == 'all':
            query = query.filter_by(is_archived=False)
    if q:
        like = f"%{q}%"
        # join product for name search
        query = query.outerjoin(Product, ProductInquiry.product_id == Product.id).filter(
            db.or_(ProductInquiry.name.ilike(like),
                   ProductInquiry.email.ilike(like),
                   ProductInquiry.whatsapp.ilike(like),
                   ProductInquiry.question.ilike(like),
                   Product.name.ilike(like))
        )
    inquiries_list = query.order_by(ProductInquiry.created_at.desc()).all()
    return render_template('admin/inquiries.html', inquiries=inquiries_list, q=q, status=status)

@bp.route('/inquiries/<int:qid>')
def inquiry_detail(qid):
    inquiry = ProductInquiry.query.get_or_404(qid)
    return render_template('admin/inquiry_detail.html', inquiry=inquiry)

@bp.route('/inquiries/<int:qid>/read', methods=['POST'])
def inquiry_toggle_read(qid):
    inquiry = ProductInquiry.query.get_or_404(qid)
    action = request.form.get('action', 'toggle')
    if action == 'read':
        inquiry.is_read = True
    elif action == 'unread':
        inquiry.is_read = False
    else:
        inquiry.is_read = not inquiry.is_read
    db.session.commit()
    flash(f"Inquiry #{qid} marked as {'read' if inquiry.is_read else 'unread'}.", 'info')
    return redirect(url_for('admin.inquiry_detail', qid=qid))

@bp.route('/inquiries/<int:qid>/archive', methods=['POST'])
def inquiry_archive(qid):
    inquiry = ProductInquiry.query.get_or_404(qid)
    inquiry.is_archived = not inquiry.is_archived
    if inquiry.is_archived:
        inquiry.is_read = True
    db.session.commit()
    flash(f"Inquiry #{qid} {'archived' if inquiry.is_archived else 'unarchived'}.", 'info')
    return redirect(url_for('admin.inquiries') if inquiry.is_archived else url_for('admin.inquiry_detail', qid=qid))

@bp.route('/inquiries/<int:qid>/delete', methods=['POST'])
def inquiry_delete(qid):
    inquiry = ProductInquiry.query.get_or_404(qid)
    db.session.delete(inquiry)
    db.session.commit()
    flash(f"Inquiry #{qid} deleted.", 'info')
    return redirect(url_for('admin.inquiries'))
