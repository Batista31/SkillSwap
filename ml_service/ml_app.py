# ML Service for Skill Matching and Proficiency Scoring
from flask import Flask, request, jsonify, g
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.linear_model import LinearRegression
import pandas as pd
import numpy as np
from pymongo import MongoClient
import requests
import mysql.connector
from dotenv import load_dotenv
import os
from urllib.parse import urlparse

load_dotenv()

app = Flask(__name__)

# MongoDB connection
mongo_client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017/'))
mongo_db = mongo_client['skillswap']

# MySQL connection from DATABASE_URL
db_url = os.getenv('DATABASE_URL', 'mysql+mysqlconnector://root:password@localhost/skillswap')
parsed = urlparse(db_url)
def get_db_connection():
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=parsed.hostname,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path.lstrip('/')
        )
    return g.db

@app.teardown_appcontext
def teardown_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

@app.route('/match', methods=['POST'])
def match_users():
    conn = get_db_connection()
    data = request.json
    user_id = data['user_id']
    desired_skill = data['skill']
    
    # Fetch user profiles from MySQL
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE user_id != %s", (user_id,))
    users = cursor.fetchall()
    
    # Simple matching based on skills offered
    cursor.execute("""
        SELECT u.*, s.name as skill_name, uso.skill_id as skill_id
        FROM users u
        JOIN user_skills_offered uso ON u.user_id = uso.user_id
        JOIN skills s ON uso.skill_id = s.skill_id
        WHERE s.name LIKE %s AND u.user_id != %s
    """, (f'%{desired_skill}%', user_id))
    matches = cursor.fetchall()
    
    # AI matching: Use TF-IDF on bios and skills
    if matches:
        # Include skill_name in the corpus to ensure non-zero similarity if bio is empty
        corpus = [f"{user['skill_name']} {user['bio'] or ''}" for user in matches]
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(corpus)
        query_vec = vectorizer.transform([desired_skill])
        similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
        
        for i, match in enumerate(matches):
            sim_score = float(similarities[i])
            # Boost score if skill name is explicitly in the search query (or vice versa)
            if desired_skill.lower() in match['skill_name'].lower():
                sim_score = max(sim_score, 0.95) # Force high match for exact skill offer
                
            match['similarity_score'] = sim_score
        
        matches.sort(key=lambda x: x['similarity_score'], reverse=True)
    
    return jsonify(matches[:10])  # Top 10 matches

@app.route('/recommend', methods=['POST'])
def recommend_users():
    conn = get_db_connection()
    data = request.json
    user_id = data['user_id']
    
    cursor = conn.cursor(dictionary=True)
    
    # 1. Get current user's desired skills and offered skills
    cursor.execute("SELECT skill_id, priority FROM user_skills_desired WHERE user_id = %s", (user_id,))
    my_desired = cursor.fetchall() # [{'skill_id': 1, 'priority': 2}, ...]
    
    cursor.execute("SELECT skill_id FROM user_skills_offered WHERE user_id = %s", (user_id,))
    my_offered = [row['skill_id'] for row in cursor.fetchall()]
    
    if not my_desired:
        return jsonify([])

    recommendations = []
    
    # 2. Find users who OFFER what I Create
    # Weighed by priority (High priority = more weight)
    for desire in my_desired:
        skill_id = desire['skill_id']
        priority = desire['priority'] # 1=High, 3=Low usually
        weight = 4 - priority if priority else 1
        
        cursor.execute("""
            SELECT u.user_id, u.display_name, u.bio, s.name as skill_name, uso.proficiency_level, uso.skill_id
            FROM users u
            JOIN user_skills_offered uso ON u.user_id = uso.user_id
            JOIN skills s ON uso.skill_id = s.skill_id
            WHERE uso.skill_id = %s AND u.user_id != %s
        """, (skill_id, user_id))
        
        potential_matches = cursor.fetchall()
        
        for match in potential_matches:
            # Check for Double Coincidence of Wants
            # Does this user WANT one of my offered skills?
            cursor.execute("""
                SELECT 1 FROM user_skills_desired 
                WHERE user_id = %s AND skill_id IN ({})
            """.format(','.join(['%s']*len(my_offered))) if my_offered else "SELECT 0", 
            [match['user_id']] + my_offered if my_offered else [])
            
            wants_mine = cursor.fetchone()
            
            
            score = weight * 10
            reason = f"Offers {match['skill_name']}"
            
            if wants_mine:
                score += 70 # Huge boost for double coincidence (Max 30+70 = 100)
                reason += " AND wants your skill (Perfect Match!)"
            
            # Proficiency boost
            if match['proficiency_level'] == 'expert':
                score += 5
            
            # Cap at 100
            score = min(score, 100)
            
            match['score'] = score
            match['reason'] = reason
            recommendations.append(match)

    # 3. Sort by score
    recommendations.sort(key=lambda x: x['score'], reverse=True)
    
    # Dedup by user_id
    seen = set()
    unique_recs = []
    for r in recommendations:
        if r['user_id'] not in seen:
            seen.add(r['user_id'])
            unique_recs.append(r)
            
    return jsonify(unique_recs[:10])

@app.route('/proficiency_score', methods=['POST'])
def calculate_proficiency():
    conn = get_db_connection()
    data = request.json
    user_id = data['user_id']
    skill_id = data['skill_id']
    
    # Fetch learning progress from MongoDB
    progress = mongo_db.learning_progress.find_one({'user_id': user_id, 'skill_id': skill_id})
    if not progress:
        return jsonify({'score': 0})
    
    # Simple scoring based on milestones and quiz scores
    milestones_completed = sum(1 for m in progress.get('milestones', []) if m.get('completed'))
    avg_quiz = np.mean(progress.get('quiz_scores', [0]))
    score = (milestones_completed * 20) + (avg_quiz * 0.8)
    
    # Post to MySQL (update user_skills_offered proficiency)
    cursor = conn.cursor()
    level = 'beginner' if score < 40 else 'intermediate' if score < 80 else 'expert'
    cursor.execute("""
        UPDATE user_skills_offered
        SET proficiency_level = %s
        WHERE user_id = %s AND skill_id = %s
    """, (level, user_id, skill_id))
    conn.commit()
    
    return jsonify({'score': score, 'level': level})

if __name__ == '__main__':
    app.run(port=5001, debug=True)