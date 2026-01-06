from app import app, db
from app.models import User
from werkzeug.security import generate_password_hash

def create_admin():
    with app.app_context():
        # Check for existing "admin" user
        admin_email = "admin"
        admin_pass = "dbmsel"
        
        user = User.query.filter_by(email=admin_email).first()
        
        if user:
            print(f"User '{admin_email}' exists. Updating privileges and password...")
            user.is_admin = True
            user.password_hash = generate_password_hash(admin_pass)
            db.session.commit()
            print("Update complete.")
        else:
            print(f"User '{admin_email}' does not exist. Creating...")
            user = User(
                email=admin_email,
                display_name="Administrator",
                password_hash=generate_password_hash(admin_pass),
                is_admin=True,
                location="System",
                bio="System Administrator"
            )
            db.session.add(user)
            db.session.commit()
            print("Creation complete.")

        # List all admins
        admins = User.query.filter_by(is_admin=True).all()
        print("\n--- Current Admins ---")
        for a in admins:
            print(f"ID: {a.user_id}, Name: {a.display_name}, Email: {a.email}")

if __name__ == "__main__":
    create_admin()
