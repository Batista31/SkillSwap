# MongoDB Initialization Script (Python)
from pymongo import MongoClient
import json

client = MongoClient('mongodb://localhost:27017/')
db = client['skillswap']

# Create collections
collections = ['learning_progress', 'video_tutorials', 'forum_discussions', 'user_activity_logs']

for coll in collections:
    if coll not in db.list_collection_names():
        db.create_collection(coll)
        print(f"Created collection: {coll}")

# Sample data insertion (optional)
# db.learning_progress.insert_one({
#     'user_id': 1,
#     'skill_id': 1,
#     'milestones': [{'name': 'Basic', 'completed': True}],
#     'quiz_scores': [85, 90],
#     'proficiency_over_time': [{'date': '2023-01-01', 'score': 70}]
# })

print("MongoDB setup complete.")