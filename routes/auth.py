from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import User
from extensions import db
from utils import login_user, logout_user, merge_guest_cart_to_user, get_current_user

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')

        if not name or not email or not password:
            flash('Name, email and password are required.', 'danger')
            return render_template('auth/register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')

        user = User(email=email, name=name, phone=phone, address=address, is_admin=False)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        merge_guest_cart_to_user(user)
        flash('Registration successful. Welcome!', 'success')
        nxt = request.args.get('next') or request.form.get('next') or url_for('public.index')
        return redirect(nxt)

    return render_template('auth/register.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            merge_guest_cart_to_user(user)
            flash('Logged in successfully.', 'success')
            nxt = request.args.get('next') or request.form.get('next') or url_for('public.index')
            return redirect(nxt)
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    logout_user()
    flash('Logged out.', 'info')
    return redirect(url_for('public.index'))
