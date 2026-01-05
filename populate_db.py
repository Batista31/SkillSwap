from app import app, db
from app.models import User, Skill, UserSkillsOffered, UserSkillsDesired, BarterTransaction, Rating, Message, CreditLedger
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import random

from sqlalchemy import text

def populate():
    with app.app_context():
        # Clear existing data
        with db.engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(text('SET FOREIGN_KEY_CHECKS = 0'))
                db.metadata.drop_all(bind=connection)
                connection.execute(text('SET FOREIGN_KEY_CHECKS = 1'))
                db.metadata.create_all(bind=connection)
                transaction.commit()
            except:
                transaction.rollback()
                raise
        
        print("Creating Skills...")
        skills_data = [
            ('Python Programming', 'Programming'), ('Web Development', 'Programming'), ('Data Science', 'Data'),
            ('Machine Learning', 'Data'), ('Graphic Design', 'Design'), ('Photography', 'Art'),
            ('Cooking', 'Culinary'), ('Music Production', 'Art'), ('Creative Writing', 'Creative'),
            ('Digital Marketing', 'Business'), ('Public Speaking', 'Communication'), ('French Language', 'Language'),
            ('Spanish Language', 'Language'), ('Guitar', 'Music'), ('Yoga', 'Health'),
            ('Video Editing', 'Media'), ('Cybersecurity', 'Tech'), ('Blockchain', 'Tech'),
            ('UI/UX Design', 'Design'), ('Piano', 'Music')
        ]
        
        skills = []
        for name, cat in skills_data:
            s = Skill(name=name, category=cat, description=f"Learn {name} from experts.")
            db.session.add(s)
            skills.append(s)
        db.session.commit()
        
        print("Creating Users...")
        users = []
        names = [
            "Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack",
            "Kevin", "Laura", "Mike", "Nina", "Oscar", "Pam", "Quinn", "Rachel", "Steve", "Tina",
            "Ursula", "Victor", "Wendy", "Xander", "Yara", "Zack", "Liam", "Mia", "Noah", "Olivia",
            "Ethan", "Ava", "Lucas", "Sophia", "Mason", "Isabella", "Logan", "Amelia", "James", "Harper"
        ]
        
        for i, name in enumerate(names):
            u = User(
                display_name=name,
                email=f"{name.lower()}@example.com",
                password_hash=generate_password_hash('password'),
                bio=f"I am {name}, passionate about learning and teaching. I love {random.choice(['technology', 'art', 'music', 'cooking'])}.",
                location="New York" if i % 2 == 0 else "San Francisco",
                created_at=datetime.utcnow() - timedelta(days=random.randint(1, 365))
            )
            # Give everyone some initial credits so they aren't broke
            db.session.add(u)
            users.append(u)
        db.session.commit()
        
        # Initial Credit Grants
        print("Granting Initial Credits...")
        for u in users:
            cl = CreditLedger(
                user_id=u.user_id,
                credit_change=10.0,
                reason="Initial Signup Bonus",
                transaction_ref="INIT",
                timestamp=u.created_at
            )
            db.session.add(cl)
        db.session.commit()
        
        print("Assigning Skills...")
        proficiency_levels = ['beginner', 'intermediate', 'expert']
        
        def get_skill(name):
            return next(s for s in skills if s.name == name)

        # Alice & Bob (Perfect Match)
        db.session.add(UserSkillsOffered(user_id=users[0].user_id, skill_id=get_skill('Python Programming').skill_id, proficiency_level='expert'))
        db.session.add(UserSkillsDesired(user_id=users[0].user_id, skill_id=get_skill('Graphic Design').skill_id, priority=1))
        
        db.session.add(UserSkillsOffered(user_id=users[1].user_id, skill_id=get_skill('Graphic Design').skill_id, proficiency_level='expert'))
        db.session.add(UserSkillsDesired(user_id=users[1].user_id, skill_id=get_skill('Python Programming').skill_id, priority=1))
        
        # Others
        for i in range(2, len(users)):
            user = users[i]
            num_offered = random.randint(1, 2)
            offered_skills = random.sample(skills, num_offered)
            for s in offered_skills:
                uso = UserSkillsOffered(
                    user_id=user.user_id,
                    skill_id=s.skill_id,
                    proficiency_level=random.choice(proficiency_levels),
                    available_hours=random.randint(5, 20)
                )
                db.session.add(uso)
            
            available_for_desire = [s for s in skills if s not in offered_skills]
            num_desired = random.randint(1, 3)
            desired_skills = random.sample(available_for_desire, num_desired)
            for j, s in enumerate(desired_skills):
                usd = UserSkillsDesired(
                    user_id=user.user_id,
                    skill_id=s.skill_id,
                    priority=j+1, 
                    target_goals="Learn basics"
                )
                db.session.add(usd)
        
        db.session.commit()
        
        print("Creating Transactions, Chats & Ratings...")
        
        # Helper to add ledger entries
        def add_ledger_entries(txn):
            cost = txn.duration_hours * 1.0
            # Debit Learner
            db.session.add(CreditLedger(
                user_id=txn.learner_id,
                credit_change=-cost,
                reason=f"Session ({txn.duration_hours}h) with {txn.teacher.display_name}",
                transaction_ref=str(txn.transaction_id),
                timestamp=txn.timestamp
            ))
            # Credit Teacher
            db.session.add(CreditLedger(
                user_id=txn.teacher_id,
                credit_change=cost,
                reason=f"Taught ({txn.duration_hours}h) {txn.learner.display_name}",
                transaction_ref=str(txn.transaction_id),
                timestamp=txn.timestamp
            ))

        # 1. Completed Transaction (History)
        txn_hist = BarterTransaction(
            teacher_id=users[1].user_id, # Bob
            learner_id=users[0].user_id, # Alice
            skill_taught=get_skill('Graphic Design').skill_id,
            skill_learned=get_skill('Python Programming').skill_id,
            status='completed',
            timestamp=datetime.utcnow() - timedelta(days=5),
            duration_hours=2.0,
            teacher_approved=True,
            learner_approved=True
        )
        db.session.add(txn_hist)
        db.session.commit()
        add_ledger_entries(txn_hist)
        
        # Messages for history
        db.session.add(Message(transaction_id=txn_hist.transaction_id, sender_id=users[0].user_id, content="Hi Bob, excited to learn!", timestamp=datetime.utcnow() - timedelta(days=6)))
        db.session.add(Message(transaction_id=txn_hist.transaction_id, sender_id=users[1].user_id, content="Hey Alice, let's schedule for Friday.", timestamp=datetime.utcnow() - timedelta(days=6, minutes=5)))

        # 2. Scheduled Transaction (Upcoming)
        txn_sched = BarterTransaction(
            teacher_id=users[0].user_id, # Alice
            learner_id=users[1].user_id, # Bob
            skill_taught=get_skill('Python Programming').skill_id,
            skill_learned=get_skill('Graphic Design').skill_id,
            status='scheduled',
            timestamp=datetime.utcnow() - timedelta(days=1),
            scheduled_start=datetime.utcnow() + timedelta(days=2),
            duration_hours=1.5
        )
        db.session.add(txn_sched)
        db.session.commit()
        
        db.session.add(Message(transaction_id=txn_sched.transaction_id, sender_id=users[1].user_id, content="Can you teach me Python lists?", timestamp=datetime.utcnow() - timedelta(days=1)))
        db.session.add(Message(transaction_id=txn_sched.transaction_id, sender_id=users[0].user_id, content="Sure! I've set the schedule for day after tomorrow.", timestamp=datetime.utcnow() - timedelta(days=1, minutes=10)))

        # Random additional data...
        for _ in range(15):
            teacher = random.choice(users)
            learner = random.choice(users)
            if teacher == learner: continue
            
            # Simple match
            t_skills = [uso.skill_id for uso in UserSkillsOffered.query.filter_by(user_id=teacher.user_id).all()]
            l_desires = [usd.skill_id for usd in UserSkillsDesired.query.filter_by(user_id=learner.user_id).all()]
            match = set(t_skills)
            skill_id = list(match)[0] if match else t_skills[0]
            l_skills = [uso.skill_id for uso in UserSkillsOffered.query.filter_by(user_id=learner.user_id).all()]
            skill_exchanged = l_skills[0]
            
            txn = BarterTransaction(
                teacher_id=teacher.user_id,
                learner_id=learner.user_id,
                skill_taught=skill_id,
                skill_learned=skill_exchanged,
                status='completed',
                timestamp=datetime.utcnow() - timedelta(days=random.randint(10, 60)),
                duration_hours=random.choice([1.0, 1.5, 2.0]),
                teacher_approved=True,
                learner_approved=True
            )
            db.session.add(txn)
            db.session.commit()
            add_ledger_entries(txn)
            
            Rating(transaction_id=txn.transaction_id, rater_id=learner.user_id, ratee_id=teacher.user_id, score=random.randint(4, 5), feedback="Good session")

        db.session.commit()
        print("Database populated with advanced workflow data and ledger entries!")

if __name__ == '__main__':
    populate()