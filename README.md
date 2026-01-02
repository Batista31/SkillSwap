# SkillSwap Platform

SkillSwap is a peer-to-peer skill exchange platform allowing users to teach and learn skills using a time-credit economy. It features AI-powered matching, real-time chat, course management, and a blockchain-based certificate system.

## 🛠️ Technology Stack
- **Backend:** Flask (Python)
- **Databases:** 
  - **MySQL:** Core relational data (Users, Transactions, Ratings, Ledger)
  - **MongoDB:** Content storage (Tutorials, Assignments, Submissions)
- **ML Service:** Scikit-learn (TF-IDF, Cosine Similarity) for user matching
- **Frontend:** Jinja2 Templates, Bootstrap 5, Custom "Genshin" Theme
- **Blockchain:** Solidity (Smart Contracts for Certificates)

---

## 🚀 Setup Instructions

### 1. Prerequisites
Ensure you have the following installed:
- **Python 3.8+**
- **MySQL Server** (running on port 3306)
- **MongoDB** (running locally on port 27017 or via Atlas)
- **Git**

### 2. Installation
Clone the repository and set up the virtual environment:

```bash
# Clone the repo
git clone <repository-url>
cd "dbms lab proj"

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Configuration

#### A. MySQL Setup
1. Open your MySQL Client (Workbench or Command Line).
2. Create the database:
   ```sql
   CREATE DATABASE skillswap_db;
   ```
3. Run the schema script to create tables:
   - File: `schema.sql`
   - Execute the contents of this file in your MySQL client against `skillswap_db`.

4. **Verify Tables:** Ensure tables like `users`, `barter_transactions`, `ratings`, `credit_ledger` exist.

#### B. MongoDB Setup
1. Ensure MongoDB is running locally.
2. The application will automatically create a database named `skillswap` and collections (`tutorials`, `assignments`) upon the first upload. No manual script is needed.

#### C. Data Seeding (Important!)
Run the following scripts in order to populate the database with initial data and structure:

```bash
# 1. Populate initial users, skills, and transactions
python populate_db.py

# 2. Update schema with required columns (Run these regardless of errors, they handle existence checks)
python add_admin_col.py
python add_duration_col.py
python add_is_read_col.py
python add_parent_col.py
```

### 4. Environment Variables (.env)
Create a file named `.env` in the root directory and add the following configuration:

```ini
# Flask Config
SECRET_KEY=your_secret_key_here
FLASK_APP=app
FLASK_ENV=development

# Database Config
DATABASE_URL=mysql+mysqlconnector://<YOUR_DB_USER>:<YOUR_DB_PASSWORD>@localhost/skillswap_db
MONGO_URI=mongodb://localhost:27017/

# Google OAuth (Optional for Demo)
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Email Config (Optional)
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
```
*Note: Replace `<YOUR_DB_USER>` and `<YOUR_DB_PASSWORD>` with your MySQL credentials.*

---

## ▶️ Running the Application

You need to run **two** terminal processes:

### Terminal 1: Main Flask Application
```bash
python -m app
```
*Access the app at: `http://127.0.0.1:5000`*

### Terminal 2: ML Service (Recommendations)
```bash
python ml_service/ml_app.py
```
*Runs on port 5001 to handle matching logic.*

---

## 🧪 Usage Guide

1.  **Register/Login:** Create a new account or use `DemoUser` / `password123` (if seeded).
2.  **Explore/Smart Match:** Find teachers based on skills you want.
3.  **Request Session:** Send a request to a teacher.
4.  **Booking (Teacher):** Go to "Pending Requests", Approve, and then Schedule the session.
5.  **Multi-Session Course:**
    - Teachers can "Add New Session" to an existing transaction to create a multi-part course.
    - Upload Tutorials/Assignments via the "Course Content" section in the transaction detail view.
6.  **Completion:**
    - Both Teacher and Learner must click "Approve Completion" after a session.
    - Credits are transferred automatically.
    - Ratings can be submitted after completion.
7.  **Certificates:** Teachers can "Graduate & Issue Certificate" for the final session.

## 📂 Project Structure
- `app/`: Main Flask application (routes, models, templates)
- `ml_service/`: Standalone Machine Learning service
- `routes/`: Blueprint definitions for different features
- `blockchain/`: Smart contracts for certificates
- `schema.sql`: Database schema definition