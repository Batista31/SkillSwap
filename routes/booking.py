# Routes for Booking & Scheduling
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import BarterTransaction, db
from sqlalchemy import or_

bp = Blueprint('booking', __name__, url_prefix='/booking')

@bp.route('/request/<int:teacher_id>/<int:skill_id>', methods=['POST'])
@login_required
def request_session(teacher_id, skill_id):
    # Find the desired skill for the learner
    desired_skill = current_user.skills_desired[0].skill_id if current_user.skills_desired else skill_id  # Default to offered skill if no desired
    transaction = BarterTransaction(
        teacher_id=teacher_id,
        learner_id=current_user.user_id,
        skill_taught=skill_id,
        skill_learned=desired_skill,
        status='pending'
    )
    db.session.add(transaction)
    db.session.commit()
    
    flash('Session request sent successfully!')
    return redirect(url_for('matching.match'))

@bp.route('/pending')
@login_required
def pending_transactions():
    
    # --- Virtual Grouping Logic (No DB Schema Changes) ---
    def group_transactions(txns):
        courses = {}
        for t in txns:
            # Key: (TeacherID, LearnerID, SkillID)
            key = (t.teacher_id, t.learner_id, t.skill_taught)
            if key not in courses:
                courses[key] = {
                    'teacher': t.teacher,
                    'learner': t.learner,
                    'skill': t.skill_taught_obj,
                    'sessions': [],
                    'latest_status': t.status,
                    'latest_timestamp': t.timestamp
                }
            courses[key]['sessions'].append(t)
            # Update latest timestamp for sorting
            if t.timestamp > courses[key]['latest_timestamp']:
                courses[key]['latest_timestamp'] = t.timestamp
                courses[key]['latest_status'] = t.status
        
        # Sort sessions within each course
        for k in courses:
            courses[k]['sessions'].sort(key=lambda x: x.timestamp, reverse=True)
            
        return courses

    # Fetch all relevant transactions for the user
    all_incoming = BarterTransaction.query.filter_by(teacher_id=current_user.user_id).all()
    all_outgoing = BarterTransaction.query.filter_by(learner_id=current_user.user_id).all()
    
    # Filter for tabs locally to ensure groups function correctly
    incoming_groups = group_transactions([t for t in all_incoming if t.status == 'pending'])
    outgoing_groups = group_transactions([t for t in all_outgoing if t.status == 'pending'])
    
    # Scheduled: Include all active (scheduled/pending) but primarily scheduled ones
    all_active = BarterTransaction.query.filter(
        or_(BarterTransaction.teacher_id == current_user.user_id, BarterTransaction.learner_id == current_user.user_id),
        BarterTransaction.status.in_(['scheduled'])
    ).order_by(BarterTransaction.scheduled_start.asc()).all()
    scheduled_groups = group_transactions(all_active)
    
    # History
    all_completed = BarterTransaction.query.filter(
        or_(BarterTransaction.teacher_id == current_user.user_id, BarterTransaction.learner_id == current_user.user_id),
        BarterTransaction.status == 'completed'
    ).order_by(BarterTransaction.timestamp.desc()).all()
    completed_groups = group_transactions(all_completed)
    
    return render_template('pending_transactions.html', 
                           incoming=incoming_groups, 
                           outgoing=outgoing_groups, 
                           scheduled=scheduled_groups, 
                           completed=completed_groups)

@bp.route('/decline/<int:txn_id>', methods=['POST'])
@login_required
def decline_transaction(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    if current_user.user_id != txn.teacher_id:
        flash('Unauthorized')
        return redirect(url_for('booking.pending_transactions'))
    
    txn.status = 'cancelled'
    db.session.commit()
    flash('Request declined.')
    return redirect(url_for('booking.pending_transactions'))

@bp.route('/approve/<int:txn_id>', methods=['POST'])
@login_required
def approve_transaction(txn_id):
    txn = BarterTransaction.query.get(txn_id)
    if txn and txn.teacher_id == current_user.user_id:
        from app.models import CreditLedger # Import inside function to avoid circular imports if any
        
        # Credit Check
        learner_credits = db.session.query(
            db.func.sum(CreditLedger.credit_change)
        ).filter_by(user_id=txn.learner_id).scalar() or 0
        
        if learner_credits < 1:
            flash('Learner has insufficient credits!', 'error')
            return redirect(url_for('booking.pending_transactions'))

        txn.status = 'completed'
        
        # Deduct from Learner
        debit = CreditLedger(
            user_id=txn.learner_id,
            credit_change=-1,
            reason=f"Session with {current_user.display_name}",
            transaction_ref=str(txn.transaction_id)
        )
        
        # Add to Teacher
        credit = CreditLedger(
            user_id=txn.teacher_id,
            credit_change=1,
            reason=f"Taught {txn.learner.display_name}",
            transaction_ref=str(txn.transaction_id)
        )
        
        db.session.add(debit)
        db.session.add(credit)
        db.session.commit()
        
        flash('Transaction approved! Credits transferred.')
    return redirect(url_for('booking.pending_transactions'))

@bp.route('/rate/<int:txn_id>', methods=['POST'])
@login_required
def rate_transaction(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    from app.models import Rating # Local import
    
    # Ensure user is part of transaction
    if current_user.user_id not in [txn.teacher_id, txn.learner_id]:
        flash('Unauthorized')
        return redirect(url_for('booking.pending_transactions'))
        
    ratee_id = txn.teacher_id if current_user.user_id == txn.learner_id else txn.learner_id
    
    score = int(request.form.get('score'))
    feedback = request.form.get('feedback')
    
    rating = Rating(
        transaction_id=txn.transaction_id,
        rater_id=current_user.user_id,
        ratee_id=ratee_id,
        score=score,
        feedback=feedback
    )
    db.session.add(rating)
    db.session.commit()
    
    flash('Rating submitted! Thank you.')
    return redirect(url_for('booking.view_transaction', txn_id=txn_id))
    
@bp.route('/transaction/<int:txn_id>')
@login_required
def view_transaction(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    if current_user.user_id not in [txn.teacher_id, txn.learner_id]:
        flash('Unauthorized')
        return redirect(url_for('booking.pending_transactions'))
    
    # Fetch siblings for "Course View"
    siblings = BarterTransaction.query.filter(
        BarterTransaction.teacher_id == txn.teacher_id,
        BarterTransaction.learner_id == txn.learner_id,
        BarterTransaction.skill_taught == txn.skill_taught
    ).order_by(BarterTransaction.timestamp.desc()).all()
    
    # Check for existing rating
    from app.models import Rating
    user_rating = Rating.query.filter_by(transaction_id=txn_id, rater_id=current_user.user_id).first()
    
    return render_template('transaction_detail.html', transaction=txn, messages=txn.messages, siblings=siblings, user_rating=user_rating)

@bp.route('/message/<int:txn_id>', methods=['POST'])
@login_required
def send_message(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    from app.models import Message
    from datetime import datetime
    
    if current_user.user_id not in [txn.teacher_id, txn.learner_id]:
        return {"status": "error", "message": "Unauthorized"}, 403
        
    data = request.get_json()
    content = data.get('content')
    
    if content:
        msg = Message(transaction_id=txn.transaction_id, sender_id=current_user.user_id, content=content)
        db.session.add(msg)
        db.session.commit()
        return {"status": "success", "content": content, "timestamp": datetime.utcnow().strftime('%H:%M')}
    
    return {"status": "error", "message": "No content"}, 400

@bp.route('/get_messages/<int:txn_id>')
@login_required
def get_messages(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    if current_user.user_id not in [txn.teacher_id, txn.learner_id]:
        return {"status": "error"}, 403
        
    messages = []
    for msg in txn.messages:
        messages.append({
            'sender': msg.sender.display_name,
            'content': msg.content,
            'timestamp': msg.timestamp.strftime('%H:%M'),
            'is_self': msg.sender_id == current_user.user_id
        })
    return messages

@bp.route('/schedule/<int:txn_id>', methods=['POST'])
@login_required
def schedule_transaction(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    if current_user.user_id != txn.teacher_id:
        flash('Only teacher can schedule.')
        return redirect(url_for('booking.view_transaction', txn_id=txn_id))
        
    scheduled_start = request.form.get('scheduled_start')
    duration = float(request.form.get('duration', 1.0))
    
    from datetime import datetime, timedelta
    txn.scheduled_start = datetime.fromisoformat(scheduled_start)
    txn.scheduled_end = txn.scheduled_start + timedelta(hours=duration)
    txn.duration_hours = duration
    txn.status = 'scheduled'
    
    db.session.commit()
    flash('Session scheduled!')
    return redirect(url_for('booking.view_transaction', txn_id=txn_id))

@bp.route('/complete/<int:txn_id>', methods=['POST'])
@login_required
def mark_complete(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    from app.models import CreditLedger
    
    if current_user.user_id == txn.teacher_id:
        txn.teacher_approved = True
    elif current_user.user_id == txn.learner_id:
        txn.learner_approved = True
    else:
        flash('Unauthorized')
        return redirect(url_for('booking.pending_transactions'))
        
    db.session.commit()
    
    # Check for Mutual Approval
    if txn.teacher_approved and txn.learner_approved:
        # Calculate Cost
        # Defensive coding: use getattr in case schema is caching old model definition
        duration = getattr(txn, 'duration_hours', 1.0)
        if duration is None: duration = 1.0
        
        cost = duration * 1 # 1 credit per hour
        
        # Check Balance again (safety)
        learner_credits = db.session.query(
            db.func.sum(CreditLedger.credit_change)
        ).filter_by(user_id=txn.learner_id).scalar() or 0
        
        if learner_credits < cost:
            flash(f'Learner needs {cost} credits! Transaction held.', 'error')
            # Revert approvals to force retry? Or just leave pending.
            # Leaving as is for now, just don't complete.
            return redirect(url_for('booking.view_transaction', txn_id=txn_id))

        txn.status = 'completed'
        
        # Transfer Credits
        debit = CreditLedger(
            user_id=txn.learner_id,
            credit_change=-cost,
            reason=f"Session ({txn.duration_hours}h) with {txn.teacher.display_name}",
            transaction_ref=str(txn.transaction_id)
        )
        credit = CreditLedger(
            user_id=txn.teacher_id,
            credit_change=cost,
            reason=f"Taught ({txn.duration_hours}h) {txn.learner.display_name}",
            transaction_ref=str(txn.transaction_id)
        )
        
        db.session.add(debit)
        db.session.add(credit)
        db.session.commit()
        flash(f'Session Completed! {cost} Credits transferred.')
    else:
        flash('Marked as complete. Waiting for partner confirmation.')
        
    return redirect(url_for('booking.view_transaction', txn_id=txn_id))

@bp.route('/book_followup/<int:txn_id>', methods=['POST'])
@login_required
def book_followup(txn_id):
    from datetime import datetime
    # Create a new transaction based on the previous one
    prev_txn = BarterTransaction.query.get_or_404(txn_id)
    
    # Verify user is part of the previous transaction
    if current_user.user_id not in [prev_txn.teacher_id, prev_txn.learner_id]:
        flash("Unauthorized.")
        return redirect(url_for('booking.view_transaction', txn_id=txn_id))

    new_txn = BarterTransaction(
        teacher_id=prev_txn.teacher_id,
        learner_id=prev_txn.learner_id,
        skill_taught=prev_txn.skill_taught,
        skill_learned=prev_txn.skill_learned,
        status='pending',
        timestamp=datetime.utcnow()
    )
    
    db.session.add(new_txn)
    db.session.commit()
    
    flash('Follow-up session created! Please schedule the time.')
    return redirect(url_for('booking.view_transaction', txn_id=new_txn.transaction_id))

@bp.route('/issue_cert/<int:txn_id>', methods=['POST'])
@login_required
def issue_certificate(txn_id):
    txn = BarterTransaction.query.get_or_404(txn_id)
    if current_user.user_id != txn.teacher_id:
        flash("Unauthorized")
        return redirect(url_for('booking.view_transaction', txn_id=txn_id))
        
    # Create Certificate
    from app.models import Certificate
    from datetime import datetime
    import uuid
    
    # Check if cert already exists for this pair/skill? 
    # For now, just issue one.
    
    cert = Certificate(
        user_id=txn.learner_id,
        skill_id=txn.skill_taught,
        blockchain_hash=f"0x{uuid.uuid4().hex}",
        ipfs_url=f"ipfs://{uuid.uuid4().hex}",
        issued_date=datetime.utcnow()
    )
    db.session.add(cert)
    db.session.commit()
    
    flash("Course Completed! Certificate Issued to Student.")
    return redirect(url_for('booking.view_transaction', txn_id=txn_id))
