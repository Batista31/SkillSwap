from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import User, BarterTransaction, db
from functools import wraps

bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("You do not have permission to access this page.", "error")
            return redirect(url_for('matching.match'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    # Stats
    user_count = User.query.count()
    txn_count = BarterTransaction.query.count()
    pending_txns = BarterTransaction.query.filter_by(status='pending').count()
    
    # Recent users
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    
    return render_template('admin_dashboard.html', 
                           user_count=user_count, 
                           txn_count=txn_count, 
                           pending_txns=pending_txns,
                           users=recent_users)

@bp.route('/promote/<int:user_id>')
@login_required
@admin_required
def promote(user_id):
    user = User.query.get_or_404(user_id)
    user.is_admin = True
    db.session.commit()
    flash(f'User {user.display_name} is now an Admin.')
    return redirect(url_for('admin.dashboard'))