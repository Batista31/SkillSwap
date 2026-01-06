from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models import User, BarterTransaction, db
from functools import wraps

bp = Blueprint('admin', __name__, url_prefix='/admin')

from app import mongo_db
from sqlalchemy import inspect
from app.models import User, BarterTransaction, Skill, UserSkillsOffered, UserSkillsDesired, Message, Rating, Certificate, CreditLedger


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



@bp.route('/users')
@login_required
@admin_required
def manage_users():
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@bp.route('/transactions')
@login_required
@admin_required
def manage_transactions():
    transactions = BarterTransaction.query.order_by(BarterTransaction.timestamp.desc()).all()
    return render_template('admin_transactions.html', transactions=transactions)

@bp.route('/promote/<int:user_id>')
@login_required
@admin_required
def promote(user_id):
    user = User.query.get_or_404(user_id)
    user.is_admin = True
    db.session.commit()
    flash(f'User {user.display_name} is now an Admin.')
    return redirect(url_for('admin.manage_users'))

@bp.route('/delete_user/<int:user_id>')
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.is_admin:
         flash('Cannot delete an admin user.', 'error')
         return redirect(url_for('admin.manage_users'))
    
    # We might need to handle cascades if not set in DB, but assuming cascade delete or doing it manually if needed.
    # Given "no schema change", we try to delete. If it fails due to FK, we might need to delete related records first.
    # Let's try to delete related records manually to be safe.
    try:
        # Delete related data manually to ensure cleanup due to lack of CASCADE in DB
        # 1. Skills
        UserSkillsOffered.query.filter_by(user_id=user.user_id).delete()
        UserSkillsDesired.query.filter_by(user_id=user.user_id).delete()
        
        # 2. Messages sent by user
        Message.query.filter_by(sender_id=user.user_id).delete()
        
        # 3. Ratings (given and received)
        Rating.query.filter_by(rater_id=user.user_id).delete()
        Rating.query.filter_by(ratee_id=user.user_id).delete()
        
        # 4. Certificates
        Certificate.query.filter_by(user_id=user.user_id).delete()
        
        # 5. Credit Ledger
        CreditLedger.query.filter_by(user_id=user.user_id).delete()
        
        # 6. Transactions (Teacher or Learner)
        # First delete messages associated with these transactions if any valid ones remain? 
        # (Though we deleted messages by sender, there might be messages in these txns sent by others? 
        #  If we delete txn, do messages have cascade? No, usually not without config.
        #  Let's find txns first.)
        
        txns_as_teacher = BarterTransaction.query.filter_by(teacher_id=user.user_id).all()
        txns_as_learner = BarterTransaction.query.filter_by(learner_id=user.user_id).all()
        
        all_txns = txns_as_teacher + txns_as_learner
        for txn in all_txns:
            # Delete messages in this transaction first
            Message.query.filter_by(transaction_id=txn.transaction_id).delete()
            # Delete ratings for this transaction
            Rating.query.filter_by(transaction_id=txn.transaction_id).delete()
            
            db.session.delete(txn)
            
        # Finally delete user
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.display_name} has been deleted.')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'error')

    return redirect(url_for('admin.manage_users'))

@bp.route('/cancel_txn/<int:txn_id>')
@login_required
@admin_required
def cancel_txn(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    txn.status = 'cancelled'
    db.session.commit()
    flash('Transaction cancelled.')
    return redirect(url_for('admin.manage_transactions'))

@bp.route('/database')
@login_required
@admin_required
def view_database():
    # MySQL Tables
    inspector = inspect(db.engine)
    sql_tables = inspector.get_table_names()
    
    # Mongo Collections
    mongo_collections = mongo_db.list_collection_names()
    
    return render_template('admin_database.html', sql_tables=sql_tables, mongo_collections=mongo_collections)

@bp.route('/database/sql/<table_name>')
@login_required
@admin_required
def view_sql_table(table_name):
    # Determine model from table name? Or just raw SQL select?
    # Using raw SQL for flexibility to view any table
    try:
        # fetch headers
        inspector = inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns(table_name)]
        
        # fetch data
        result = db.session.execute(db.text(f"SELECT * FROM {table_name} LIMIT 100"))
        rows = result.fetchall()
        return render_template('admin_table_view.html', table_name=table_name, columns=columns, rows=rows, db_type='MySQL')
    except Exception as e:
        flash(f"Error viewing table: {e}", "error")
        return redirect(url_for('admin.view_database'))

@bp.route('/database/mongo/<collection_name>')
@login_required
@admin_required
def view_mongo_collection(collection_name):
    import json
    from bson import json_util
    try:
        collection = mongo_db[collection_name]
        raw_docs = list(collection.find().limit(50))
        # Serialize MongoDB specific types (ObjectId, datetime) to JSON-friendly format
        documents = json.loads(json_util.dumps(raw_docs))
        return render_template('admin_collection_view.html', collection_name=collection_name, documents=documents, db_type='MongoDB')
    except Exception as e:
        flash(f"Error viewing collection: {e}", "error")
        return redirect(url_for('admin.view_database'))
