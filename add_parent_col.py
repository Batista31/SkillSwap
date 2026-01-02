
from app import app, db
from sqlalchemy import text

def update_schema():
    with app.app_context():
        with db.engine.connect() as conn:
            # 1. Add parent_id
            try:
                conn.execute(text("ALTER TABLE barter_transactions ADD COLUMN parent_id INT DEFAULT NULL"))
                print("Added parent_id column")
                conn.execute(text("ALTER TABLE barter_transactions ADD CONSTRAINT fk_parent_txn FOREIGN KEY (parent_id) REFERENCES barter_transactions(transaction_id)"))
                print("Added foreign key constraint")
            except Exception as e:
                print(f"parent_id error (likely exists): {e}")

            # 2. Add session_order
            try:
                conn.execute(text("ALTER TABLE barter_transactions ADD COLUMN session_order INT DEFAULT 1"))
                print("Added session_order column")
            except Exception as e:
                print(f"session_order error: {e}")

            conn.commit()

if __name__ == "__main__":
    update_schema()
