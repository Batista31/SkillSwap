# Routes for Tutorials and Assignments
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models import Skill, db
from pymongo import MongoClient
from datetime import datetime
from bson.objectid import ObjectId
import os

bp = Blueprint('content', __name__, url_prefix='/content')

mongo_client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017/'))
mongo_db = mongo_client['skillswap']

@bp.route('/upload_tutorial', methods=['GET', 'POST'])
@login_required
def upload_tutorial():
    if request.method == 'POST':
        skill_id = request.form['skill_id']
        title = request.form['title']
        description = request.form['description']
        file = request.files.get('file')
        
        file_data = None
        if file:
            file_data = file.read()  # Store binary data
        
        tutorial = {
            'skill_id': int(skill_id),
            'transaction_id': request.form.get('transaction_id'), # Link to Course
            'user_id': current_user.user_id,
            'title': title,
            'description': description,
            'content': request.form.get('content', ''),
            'file_name': file.filename if file else None,
            'file_data': file_data,
            'created_at': str(datetime.utcnow())
        }
        mongo_db.tutorials.insert_one(tutorial)
        flash('Tutorial uploaded successfully!')
        return redirect(request.referrer or url_for('profile.view'))
    
    skills = Skill.query.all()
    # Pass transaction_id if present
    txn_id = request.args.get('transaction_id')
    return render_template('upload_tutorial.html', skills=skills, transaction_id=txn_id)

@bp.route('/tutorials/<int:skill_id>')
@login_required
def view_tutorials(skill_id):
    # Optional filtering by transaction
    txn_id = request.args.get('transaction_id')
    
    if txn_id:
        # If linked to a course, fetch ALL content for that course regardless of skill tag
        query = {'transaction_id': str(txn_id)}
    else:
        # Otherwise fall back to skill-based browsing
        query = {'skill_id': skill_id}
    
    print(f"DEBUG: view_tutorials query params: skill_id={skill_id} (type {type(skill_id)}), txn_id={txn_id} (type {type(txn_id)})")
    print(f"DEBUG: Mongo Query: {query}")
        
    tutorials = list(mongo_db.tutorials.find(query))
    print(f"DEBUG: Found {len(tutorials)} tutorials")
    
    skill = Skill.query.get(skill_id)
    return render_template('tutorials.html', tutorials=tutorials, skill=skill)

@bp.route('/upload_assignment', methods=['GET', 'POST'])
@login_required
def upload_assignment():
    if request.method == 'POST':
        skill_id = request.form['skill_id']
        title = request.form['title']
        description = request.form['description']
        file = request.files.get('file')
        
        file_data = None
        if file:
            file_data = file.read()
        
        assignment = {
            'skill_id': int(skill_id),
            'transaction_id': request.form.get('transaction_id'), # Link to Course
            'user_id': current_user.user_id,
            'title': title,
            'description': description,
            'file_name': file.filename if file else None,
            'file_data': file_data,
            'submissions': [],
            'due_date': None, # For scheduling
            'created_at': str(datetime.utcnow())
        }
        mongo_db.assignments.insert_one(assignment)
        flash('Assignment uploaded!')
        return redirect(request.referrer or url_for('profile.view'))
    
    skills = Skill.query.all()
    txn_id = request.args.get('transaction_id')
    return render_template('upload_assignment.html', skills=skills, transaction_id=txn_id)

@bp.route('/assignments/<int:skill_id>')
@login_required
def view_assignments(skill_id):
    txn_id = request.args.get('transaction_id')
    
    if txn_id:
        query = {'transaction_id': str(txn_id)}
    else:
        query = {'skill_id': skill_id}
        
    print(f"DEBUG: view_assignments query params: skill_id={skill_id}, txn_id={txn_id}")
    print(f"DEBUG: Mongo Query: {query}")
    
    assignments = list(mongo_db.assignments.find(query))
    print(f"DEBUG: Found {len(assignments)} assignments")
    
    skill = Skill.query.get(skill_id)
    return render_template('assignments.html', assignments=assignments, skill=skill)

@bp.route('/submit_assignment/<assignment_id>', methods=['POST'])
@login_required
def submit_assignment(assignment_id):
    file = request.files.get('file')
    submission = request.form.get('content', '')
    
    file_data = None
    if file:
        file_data = file.read()
        
    submission_data = {
        'submission_id': str(ObjectId()),
        'user_id': current_user.user_id,
        'content': submission,
        'file_name': file.filename if file else None,
        'file_data': file_data,
        'submitted_at': str(datetime.utcnow()),
        'grade': None,
        'remarks': None
    }
    
    mongo_db.assignments.update_one(
        {'_id': ObjectId(assignment_id)},
        {'$push': {'submissions': submission_data}}
    )
    flash('Assignment submitted!')
    return redirect(request.referrer)

@bp.route('/grade_submission/<assignment_id>/<submission_id>', methods=['POST'])
@login_required
def grade_submission(assignment_id, submission_id):
    grade = request.form['grade']
    remarks = request.form['remarks']
    
    # Update the specific submission in the submissions array
    mongo_db.assignments.update_one(
        {'_id': ObjectId(assignment_id), 'submissions.submission_id': submission_id},
        {'$set': {
            'submissions.$.grade': grade,
            'submissions.$.remarks': remarks
        }}
    )
    flash('Graded successfully!')
    return redirect(request.referrer)

@bp.route('/schedule_assignment/<assignment_id>', methods=['POST'])
@login_required
def schedule_assignment(assignment_id):
    due_date = request.form['due_date']
    mongo_db.assignments.update_one(
        {'_id': ObjectId(assignment_id)},
        {'$set': {'due_date': due_date}}
    )
    flash('Assignment scheduled!')
    return redirect(request.referrer)

@bp.route('/download_tutorial/<tutorial_id>')
@login_required
def download_tutorial(tutorial_id):
    tutorial = mongo_db.tutorials.find_one({'_id': ObjectId(tutorial_id)})
    if tutorial and tutorial.get('file_data'):
        from flask import send_file
        import io
        return send_file(io.BytesIO(tutorial['file_data']), download_name=tutorial['file_name'], as_attachment=True)
    flash('File not found')
    return redirect(request.referrer)

@bp.route('/download_assignment/<assignment_id>')
@login_required
def download_assignment(assignment_id):
    assignment = mongo_db.assignments.find_one({'_id': ObjectId(assignment_id)})
    if assignment and assignment.get('file_data'):
        from flask import send_file
        import io
        return send_file(io.BytesIO(assignment['file_data']), download_name=assignment['file_name'], as_attachment=True)
    flash('File not found')
    return redirect(request.referrer)

@bp.route('/download_submission/<assignment_id>/<submission_id>')
@login_required
def download_submission(assignment_id, submission_id):
    assignment = mongo_db.assignments.find_one({
        '_id': ObjectId(assignment_id), 
        'submissions.submission_id': submission_id
    }, {'submissions.$': 1})
    
    if assignment and assignment.get('submissions'):
        submission = assignment['submissions'][0]
        if submission.get('file_data'):
            from flask import send_file
            import io
            return send_file(io.BytesIO(submission['file_data']), download_name=submission['file_name'], as_attachment=True)
            
    flash('File not found')
    return redirect(request.referrer)