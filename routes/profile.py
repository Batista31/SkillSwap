# Routes for Profile Management
from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import login_required, current_user
from app.models import User, Skill, UserSkillsOffered, UserSkillsDesired, db

bp = Blueprint('profile', __name__, url_prefix='/profile')

@bp.route('/')
@login_required
def view():
    return render_template('profile.html', user=current_user)

@bp.route('/<int:user_id>')
@login_required
def view_user(user_id):
    user = User.query.get_or_404(user_id)
    return render_template('profile.html', user=user)

@bp.route('/edit', methods=['GET', 'POST'])
@login_required
def edit():
    if request.method == 'POST':
        current_user.display_name = request.form['display_name']
        current_user.bio = request.form['bio']
        current_user.location = request.form['location']
        current_user.languages = request.form['languages']
        current_user.wallet_address = request.form['wallet_address']
        db.session.commit()
        return redirect(url_for('profile.view'))
    
    return render_template('edit_profile.html')

@bp.route('/skills', methods=['GET', 'POST'])
@login_required
def manage_skills():
    if request.method == 'POST':
        # Add offered skill
        skill_id = request.form.get('offered_skill')
        level = request.form.get('level')
        # Hours deprecated, defaulting to 0 as per user request
        offered = UserSkillsOffered(user_id=current_user.user_id, skill_id=skill_id, proficiency_level=level, available_hours=0)
        db.session.add(offered)
        
        
        # Add desired skill
        desired_skill_id = request.form.get('desired_skill')
        # Map Level to Priority (1=Beginner, 2=Intermediate, 3=Expert)
        level_priority = request.form.get('desired_level', 1) 
        goals = request.form.get('goals')
        desired = UserSkillsDesired(user_id=current_user.user_id, skill_id=desired_skill_id, priority=level_priority, target_goals=goals)
        db.session.add(desired)
        
        db.session.commit()
    
    skills = Skill.query.all()
    return render_template('manage_skills.html', skills=skills)
