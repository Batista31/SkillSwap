# Routes for Credits Ledger & Accounting
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import CreditLedger, db

bp = Blueprint('credits', __name__, url_prefix='/credits')

@bp.route('/')
@login_required
def ledger():
    # Calculate current balance
    credits = db.session.query(
        db.func.sum(CreditLedger.credit_change)
    ).filter_by(user_id=current_user.user_id).scalar() or 0
    
    entries = CreditLedger.query.filter_by(user_id=current_user.user_id).order_by(CreditLedger.timestamp.desc()).all()
    
    return render_template('credits.html', balance=credits, entries=entries)