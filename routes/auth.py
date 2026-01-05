# Routes for Authentication
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import User, CreditLedger, db
import requests

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        display_name = request.form['display_name']
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered')
            return redirect(url_for('auth.register'))
        
        user = User(
            email=email,
            password_hash=generate_password_hash(password),
            display_name=display_name
        )
        db.session.add(user)
        db.session.commit()
        
        # Welcome Bonus
        bonus = CreditLedger(
            user_id=user.user_id,
            credit_change=5,
            reason="Welcome Bonus",
            transaction_ref="signup_bonus"
        )
        db.session.add(bonus)
        db.session.commit()
        
        login_user(user)
        return redirect(url_for('profile.edit'))
    
    return render_template('register.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('profile.view'))
        flash('Invalid credentials')
    
    return render_template('login.html')

@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

# OAuth Routes
@bp.route('/google')
def google_login():
    from app import oauth
    redirect_uri = url_for('auth.google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@bp.route('/google/callback')
def google_callback():
    from app import oauth
    token = oauth.google.authorize_access_token()
    resp = oauth.google.get('userinfo')
    user_info = resp.json()
    
    email = user_info['email']
    name = user_info.get('name', email.split('@')[0])
    print("OAuth user logged in:", email)

    # Trust the email from Google
    user = User.query.filter_by(email=email).first()
    if not user:
        # Auto-register
        user = User(
            email=email,
            display_name=name,
            password_hash=generate_password_hash('google_oauth_placeholder'), # Random placeholder
            is_admin=False
        )
        db.session.add(user)
        db.session.commit()

        # Welcome Bonus
        bonus = CreditLedger(
            user_id=user.user_id,
            credit_change=5,
            reason="Welcome Bonus",
            transaction_ref="signup_bonus"
        )
        db.session.add(bonus)
        db.session.commit()
    
    login_user(user)
    return redirect(url_for('profile.view'))