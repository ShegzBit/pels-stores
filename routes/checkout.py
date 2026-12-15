from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import Product, CartItem, Order, OrderItem
from extensions import db
from utils import get_current_user, get_user_cart_items, get_guest_cart_items, login_required
from email_service import send_order_emails

bp = Blueprint('checkout', __name__)

def compute_cart_items():
    user = get_current_user()
    if user:
        raw = get_user_cart_items(user)
        items = [{'product': r['product'], 'quantity': r['quantity'], 'unit_price': r['product'].effective_price(), 'line_total': r['line_total']} for r in raw]
        return user, items
    else:
        raw = get_guest_cart_items()
        items = [{'product': r['product'], 'quantity': r['quantity'], 'unit_price': r['product'].effective_price(), 'line_total': r['line_total']} for r in raw]
        return None, items

@bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    user = get_current_user()
    if not user:
        flash('Please register or log in to place an order. Guests can browse but must register before checkout.', 'warning')
        return redirect(url_for('auth.register', next=url_for('checkout.checkout')))

    # get cart
    _, items = compute_cart_items()
    if not items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('cart.view_cart'))

    subtotal = sum(i['line_total'] for i in items)
    # discount_total vs subtotal: already discounted prices used, so compute original vs discounted
    original_total = sum(i['product'].price * i['quantity'] for i in items)
    discount_total = original_total - subtotal

    if request.method == 'POST':
        name = request.form.get('name', '').strip() or user.name
        email = request.form.get('email', '').strip().lower() or user.email
        phone = request.form.get('phone', '').strip() or user.phone or ''
        address = request.form.get('address', '').strip() or user.address or ''
        notes = request.form.get('notes', '').strip()

        if not name or not email or not address:
            flash('Name, email and shipping address are required.', 'danger')
            return render_template('checkout.html', items=items, subtotal=subtotal, discount_total=discount_total, total=subtotal, user=user)

        # stock validation
        for i in items:
            p = i['product']
            # refresh
            db.session.refresh(p)
            if p.stock_quantity < i['quantity']:
                flash(f'Sorry, {p.name} only has {p.stock_quantity} units left. Please update cart.', 'danger')
                return redirect(url_for('cart.view_cart'))

        # create order
        order = Order(
            user_id=user.id,
            email=email,
            customer_name=name,
            phone=phone,
            shipping_address=address,
            notes=notes,
            subtotal=original_total,
            discount_total=discount_total,
            total=subtotal,
            status='pending'
        )
        db.session.add(order)
        db.session.flush()  # get order.id

        for i in items:
            p = i['product']
            oi = OrderItem(
                order_id=order.id,
                product_id=p.id,
                product_name_snapshot=p.name,
                unit_price=i['unit_price'],
                quantity=i['quantity'],
                line_total=i['line_total']
            )
            db.session.add(oi)
            # decrement stock
            p.stock_quantity -= i['quantity']

        # clear cart
        CartItem.query.filter_by(user_id=user.id).delete()
        db.session.commit()
        # reload with items for email rendering (avoid detached relationship after commit)
        try:
            from sqlalchemy.orm import joinedload
            order = db.session.query(Order).options(joinedload(Order.items)).filter_by(id=order.id).one()
        except Exception:
            order = Order.query.get(order.id)

        # send emails (HTML Atelier + plain, distinct business/customer)
        send_order_emails(order)

        flash(f'Order #{order.id} placed successfully! A confirmation email has been sent.', 'success')
        return redirect(url_for('checkout.order_success', order_id=order.id))

    total = subtotal
    return render_template('checkout.html', items=items, subtotal=original_total, discount_total=discount_total, total=total, user=user)

@bp.route('/order/success/<int:order_id>')
def order_success(order_id):
    order = Order.query.get_or_404(order_id)
    user = get_current_user()
    if not user or (order.user_id != user.id and not user.is_admin):
        flash('Access denied.', 'danger')
        return redirect(url_for('public.index'))
    return render_template('order_success.html', order=order)

@bp.route('/my-orders')
def my_orders():
    user = get_current_user()
    if not user:
        flash('Please log in to view orders.', 'warning')
        return redirect(url_for('auth.login', next=url_for('checkout.my_orders')))
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()
    return render_template('my_orders.html', orders=orders)

@bp.route('/order/<int:order_id>')
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    user = get_current_user()
    if not user or (order.user_id != user.id and not user.is_admin):
        flash('Access denied.', 'danger')
        return redirect(url_for('public.index'))
    return render_template('order_detail.html', order=order)
