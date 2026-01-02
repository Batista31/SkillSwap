from app import app, db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE barter_transactions ADD COLUMN duration_hours FLOAT DEFAULT 1.0;"))
            conn.commit()
        print("Successfully added 'duration_hours' column to 'barter_transactions' table.")
    except Exception as e:
        print(f"Error (column might already exist): {e}")
