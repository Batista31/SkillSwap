from app import app, db
from app.models import User, BarterTransaction, Certificate, Skill
from sqlalchemy import text
import sys

def view_data():
    with app.app_context():
        print("="*50)
        print("🔬 DATABASE INSPECTOR")
        print("="*50)
        
        # 1. Users
        print(f"\n👥 USERS ({User.query.count()})")
        print("-" * 80)
        print(f"{'ID':<4} | {'Name':<15} | {'Email':<25} | {'Wallet':<40}")
        print("-" * 80)
        for u in User.query.all():
            wallet = u.wallet_address if u.wallet_address else "NOT SET"
            print(f"{u.user_id:<4} | {u.display_name:<15} | {u.email:<25} | {wallet:<40}")

        # 2. Transactions
        print(f"\n🤝 TRANSACTIONS ({BarterTransaction.query.count()})")
        print("-" * 80)
        print(f"{'ID':<4} | {'Teacher':<10} | {'Learner':<10} | {'Skill':<15} | {'Status':<10}")
        print("-" * 80)
        for t in BarterTransaction.query.all():
            print(f"{t.transaction_id:<4} | {t.teacher.display_name:<10} | {t.learner.display_name:<10} | {t.skill_taught_obj.name:<15} | {t.status:<10}")

        # 3. Certificates
        print(f"\n🎓 CERTIFICATES ({Certificate.query.count()})")
        print("-" * 80)
        print(f"{'ID':<4} | {'User':<15} | {'Skill':<20} | {'Hash'}")
        print("-" * 80)
        for c in Certificate.query.all():
            print(f"{c.certificate_id:<4} | {c.user.display_name:<15} | {c.skill.name:<20} | {c.blockchain_hash[:20]}...")

        print("\n" + "="*50)

    # MongoDB
    try:
        from pymongo import MongoClient
        print("\n🍂 MONGODB INSPECTOR")
        print("="*50)
        client = MongoClient('mongodb://localhost:27017/')
        mongo_db = client['skillswap']
        cols = mongo_db.list_collection_names()
        print(f"Collections: {cols}")
        
        for col_name in cols:
            count = mongo_db[col_name].count_documents({})
            print(f"- {col_name}: {count} documents")
            # Show one sample, but safely
            if count > 0:
                sample = mongo_db[col_name].find_one()
                # Sanitize sample for printing
                safe_sample = {}
                for k, v in sample.items():
                    if isinstance(v, bytes):
                        safe_sample[k] = f"<BINARY DATA: {len(v)} bytes>"
                    elif isinstance(v, list):
                        # check list items for binary
                        safe_list = []
                        for item in v:
                            if isinstance(item, dict):
                                safe_item = {}
                                for sk, sv in item.items():
                                    if isinstance(sv, bytes):
                                        safe_item[sk] = f"<BINARY DATA: {len(sv)} bytes>"
                                    else:
                                        safe_item[sk] = sv
                                safe_list.append(safe_item)
                            else:
                                safe_list.append(item)
                        safe_sample[k] = safe_list
                    else:
                        safe_sample[k] = v
                
                print(f"  Sample: {safe_sample}")
        
    except Exception as e:
        print(f"\n⚠️ MongoDB Error: {e}")

if __name__ == "__main__":
    view_data()
