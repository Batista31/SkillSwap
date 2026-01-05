# SkillSwap Platform - Main Application
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from pymongo import MongoClient
import os
from dotenv import load_dotenv
from authlib.integrations.flask_client import OAuth

import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(BASE_DIR, '.env'))


app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'mysql+mysqlconnector://user:password@localhost/skillswap')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Google OAuth Config
app.config['GOOGLE_CLIENT_ID'] = os.getenv('GOOGLE_CLIENT_ID')
app.config['GOOGLE_CLIENT_SECRET'] = os.getenv('GOOGLE_CLIENT_SECRET')

db = SQLAlchemy(app)
oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=app.config['GOOGLE_CLIENT_ID'],
    client_secret=app.config['GOOGLE_CLIENT_SECRET'],
    access_token_url='https://accounts.google.com/o/oauth2/token',
    access_token_params=None,
    authorize_url='https://accounts.google.com/o/oauth2/auth',
    authorize_params=None,
    api_base_url='https://www.googleapis.com/oauth2/v1/',
    userinfo_endpoint='https://openidconnect.googleapis.com/v1/userinfo',  # This is only needed if using openId fetch
    client_kwargs={'scope': 'email profile'},
)

login_manager = LoginManager(app)
login_manager.login_view = 'auth.login'

# MongoDB client
mongo_client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017/'))
mongo_db = mongo_client['skillswap']

from routes import auth, profile, matching, booking, credits, admin, content

app.register_blueprint(auth.bp)
app.register_blueprint(profile.bp)
app.register_blueprint(matching.bp)
app.register_blueprint(booking.bp)
app.register_blueprint(credits.bp)
app.register_blueprint(content.bp)
app.register_blueprint(admin.bp)

@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))

@app.route('/_mongo_test')
def mongo_test():
    mongo_db.test.insert_one({"status": "ok"})
    return "Mongo OK"

@app.route('/')
def index():
    from flask import redirect, url_for
    from flask_login import current_user
    if current_user.is_authenticated:
        return redirect(url_for('matching.match'))
    return redirect(url_for('auth.login'))

if __name__ == '__main__':
    app.run(debug=True)