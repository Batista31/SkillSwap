# Routes for Discovery & Matching
from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
import requests
from app.models import Rating, db

bp = Blueprint('matching', __name__, url_prefix='/matching')

@bp.route('/', methods=['GET', 'POST'])
@login_required
def match():
    if request.method == 'POST':
        skill = request.form['skill']
        # Call ML service
        response = requests.post('http://localhost:5001/match', json={'user_id': current_user.user_id, 'skill': skill})
        matches = response.json() if response.status_code == 200 else []
        # Filter results
        location_filter = request.form.get('location')
        level_filter = request.form.get('level')
        
        filtered_matches = []
        for match in matches:
            # Location Filter (Case-insensitive partial match)
            if location_filter and location_filter.lower() not in (match.get('location') or '').lower():
                continue
                
            # Proficiency Filter (Exact match)
            if level_filter and level_filter != 'all' and match.get('proficiency_level') != level_filter:
                continue
                
            filtered_matches.append(match)
            
        matches = filtered_matches

        # Fetch ratings for each match
        for match in matches:
            avg_rating = db.session.query(db.func.avg(Rating.score)).filter(Rating.ratee_id == match['user_id']).scalar()
            match['avg_rating'] = round(avg_rating, 1) if avg_rating else 0
        
        return render_template('matches.html', matches=matches, filters=request.form)
    
    return render_template('find_match.html')

@bp.route('/recommendations')
@login_required
def recommendations():
    # Call ML service for smart recommendations
    try:
        response = requests.post('http://localhost:5001/recommend', json={'user_id': current_user.user_id})
        recs = response.json() if response.status_code == 200 else []
    except Exception as e:
        print(f"Error connecting to ML service: {e}")
        import traceback
        traceback.print_exc()
        recs = []
    
    # Fetch ratings
    for rec in recs:
        avg_rating = db.session.query(db.func.avg(Rating.score)).filter(Rating.ratee_id == rec['user_id']).scalar()
        rec['avg_rating'] = round(avg_rating, 1) if avg_rating else 0
        
    return render_template('recommendations.html', recommendations=recs)