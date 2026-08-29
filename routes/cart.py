from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from models import Product, CartItem
from extensions import db
from utils import get_current_user, get_user_cart_items, get_guest_cart_items

bp = Blueprint('cart', __name__)

@bp.route('/cart')
def view_cart():
    user = get_current_user()
    if user:
        items = get_user_cart_items(user)
        # compute totals
        subtotal = sum(i['line_total'] for i in items)
        # items already use discounted price
    else:
        items = get_guest_cart_items()
        subtotal = sum(i['line_total'] for i in items)
    return render_template('cart.html', items=items, subtotal=subtotal, is_guest=(user is None))

@bp.route('/cart/add', methods=['POST'])
def add_to_cart():
    product_id = request.form.get('product_id', type=int)
    qty = request.form.get('quantity', type=int) or 1
    qty = max(1, qty)
    product = Product.query.get_or_404(product_id)
    if product.is_out_of_stock:
        flash(f'{product.name} is out of stock.', 'danger')
        return redirect(request.referrer or url_for('public.index'))
    if qty > product.stock_quantity:
        flash(f'Only {product.stock_quantity} units available.', 'warning')
        qty = product.stock_quantity

    user = get_current_user()
    if user:
        existing = CartItem.query.filter_by(user_id=user.id, product_id=product.id).first()
        if existing:
            new_qty = existing.quantity + qty
            if new_qty > product.stock_quantity:
                new_qty = product.stock_quantity
                flash(f'Cart updated to max available stock ({new_qty}).', 'warning')
            existing.quantity = new_qty
        else:
            db.session.add(CartItem(user_id=user.id, product_id=product.id, quantity=qty))
        db.session.commit()
    else:
        cart = session.get('guest_cart', {})
        key = str(product.id)
        current = cart.get(key, 0)
        new_qty = current + qty
        if new_qty > product.stock_quantity:
            new_qty = product.stock_quantity
            flash(f'Cart updated to max available stock ({new_qty}).', 'warning')
        cart[key] = new_qty
        session['guest_cart'] = cart
        session.modified = True

    flash(f'Added {product.name} to cart.', 'success')
    return redirect(request.referrer or url_for('cart.view_cart'))

@bp.route('/cart/update', methods=['POST'])
def update_cart():
    product_id = request.form.get('product_id', type=int)
    qty = request.form.get('quantity', type=int) or 1
    product = Product.query.get_or_404(product_id)
    user = get_current_user()

    if qty <= 0:
        return remove_from_cart_post(product_id)

    if qty > product.stock_quantity:
        qty = product.stock_quantity
        flash(f'Only {product.stock_quantity} available.', 'warning')

    if user:
        item = CartItem.query.filter_by(user_id=user.id, product_id=product.id).first()
        if item:
            item.quantity = qty
            db.session.commit()
    else:
        cart = session.get('guest_cart', {})
        cart[str(product.id)] = qty
        session['guest_cart'] = cart
        session.modified = True

    flash('Cart updated.', 'info')
    return redirect(url_for('cart.view_cart'))

@bp.route('/cart/remove', methods=['POST'])
def remove_from_cart():
    product_id = request.form.get('product_id', type=int)
    return remove_from_cart_post(product_id)

def remove_from_cart_post(product_id):
    user = get_current_user()
    if user:
        CartItem.query.filter_by(user_id=user.id, product_id=product_id).delete()
        db.session.commit()
    else:
        cart = session.get('guest_cart', {})
        cart.pop(str(product_id), None)
        session['guest_cart'] = cart
        session.modified = True
    flash('Item removed from cart.', 'info')
    return redirect(url_for('cart.view_cart'))

@bp.route('/cart/clear', methods=['POST'])
def clear_cart():
    user = get_current_user()
    if user:
        CartItem.query.filter_by(user_id=user.id).delete()
        db.session.commit()
    else:
        session.pop('guest_cart', None)
    flash('Cart cleared.', 'info')
    return redirect(url_for('cart.view_cart'))
