from app import app, db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE messages ADD COLUMN is_read BOOLEAN DEFAULT FALSE;"))
            conn.commit()
        print("Successfully added 'is_read' column to 'messages' table.")
    except Exception as e:
        print(f"Error (column might already exist): {e}")
