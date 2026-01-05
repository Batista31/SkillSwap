# Database Models
from app import db
from flask_login import UserMixin
from datetime import datetime

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    bio = db.Column(db.Text)
    location = db.Column(db.String(100))
    languages = db.Column(db.String(255))  # JSON string
    wallet_address = db.Column(db.String(255))
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)

    # Relationships
    skills_offered = db.relationship('UserSkillsOffered', backref='user', lazy=True)
    skills_desired = db.relationship('UserSkillsDesired', backref='user', lazy=True)
    certificates = db.relationship('Certificate', backref='user', lazy=True)

    @property
    def credit_balance(self):
        # Calculate balance dynamically from ledger
        balance = db.session.query(db.func.sum(CreditLedger.credit_change)).filter_by(user_id=self.user_id).scalar()
        return balance if balance is not None else 0

    def get_id(self):
        return str(self.user_id)

class Skill(db.Model):
    __tablename__ = 'skills'
    skill_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100))
    description = db.Column(db.Text)

class UserSkillsOffered(db.Model):
    __tablename__ = 'user_skills_offered'
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.skill_id'), primary_key=True)
    proficiency_level = db.Column(db.Enum('beginner', 'intermediate', 'expert'), nullable=False)
    available_hours = db.Column(db.Integer, default=0)

    skill = db.relationship('Skill', backref='offered_by')

class UserSkillsDesired(db.Model):
    __tablename__ = 'user_skills_desired'
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.skill_id'), primary_key=True)
    priority = db.Column(db.Integer)
    target_goals = db.Column(db.Text)

    skill = db.relationship('Skill', backref='desired_by')

class BarterTransaction(db.Model):
    __tablename__ = 'barter_transactions'
    transaction_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    learner_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    skill_taught = db.Column(db.Integer, db.ForeignKey('skills.skill_id'), nullable=False)
    skill_learned = db.Column(db.Integer, db.ForeignKey('skills.skill_id'), nullable=False)
    status = db.Column(db.Enum('pending', 'scheduled', 'completed', 'cancelled'), default='pending')
    blockchain_hash = db.Column(db.String(255))
    timestamp = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    # New Fields for Advanced Workflow
    scheduled_start = db.Column(db.DateTime)
    scheduled_end = db.Column(db.DateTime)
    duration_hours = db.Column(db.Float, default=1.0)
    teacher_approved = db.Column(db.Boolean, default=False)
    learner_approved = db.Column(db.Boolean, default=False)

    teacher = db.relationship('User', foreign_keys=[teacher_id], backref='taught_transactions')
    learner = db.relationship('User', foreign_keys=[learner_id], backref='learned_transactions')
    skill_taught_obj = db.relationship('Skill', foreign_keys=[skill_taught])
    skill_learned_obj = db.relationship('Skill', foreign_keys=[skill_learned])
    
    messages = db.relationship('Message', backref='transaction', lazy=True, cascade="all, delete-orphan")

class Message(db.Model):
    __tablename__ = 'messages'
    message_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('barter_transactions.transaction_id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    sender = db.relationship('User', foreign_keys=[sender_id])

class Rating(db.Model):
    __tablename__ = 'ratings'
    rating_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('barter_transactions.transaction_id'), nullable=False)
    rater_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    ratee_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)  # 1-5
    feedback = db.Column(db.Text)

    rater = db.relationship('User', foreign_keys=[rater_id])
    ratee = db.relationship('User', foreign_keys=[ratee_id])

class Certificate(db.Model):
    __tablename__ = 'certificates'
    certificate_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.skill_id'), nullable=False)
    blockchain_hash = db.Column(db.String(255), nullable=False)
    ipfs_url = db.Column(db.String(255))
    issued_date = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    skill = db.relationship('Skill')

class CreditLedger(db.Model):
    __tablename__ = 'credit_ledger'
    ledger_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    credit_change = db.Column(db.Numeric(10, 2), nullable=False)
    reason = db.Column(db.String(255))
    transaction_ref = db.Column(db.String(255))
    timestamp = db.Column(db.TIMESTAMP, default=datetime.utcnow)