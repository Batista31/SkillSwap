from app import app, db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_admin BOOLEAN DEFAULT FALSE;"))
            conn.commit()
        print("Successfully added is_admin to users table.")
    except Exception as e:
        print(f"Error (column might exist): {e}")
