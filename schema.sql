-- MySQL Schema for SkillSwap
CREATE DATABASE IF NOT EXISTS skillswap;
USE skillswap;

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(100) NOT NULL,
    bio TEXT,
    location VARCHAR(100),
    languages VARCHAR(255),
    wallet_address VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE skills (
    skill_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(100),
    description TEXT
);

CREATE TABLE user_skills_offered (
    user_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency_level ENUM('beginner', 'intermediate', 'expert') NOT NULL,
    available_hours INT DEFAULT 0,
    PRIMARY KEY (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE user_skills_desired (
    user_id INT NOT NULL,
    skill_id INT NOT NULL,
    priority INT,
    target_goals TEXT,
    PRIMARY KEY (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE user_availability (
    availability_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    day_of_week ENUM('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday') NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE barter_transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    teacher_id INT NOT NULL,
    learner_id INT NOT NULL,
    skill_taught INT NOT NULL,
    skill_learned INT NOT NULL,
    status ENUM('pending', 'scheduled', 'completed', 'cancelled') DEFAULT 'pending',
    blockchain_hash VARCHAR(255),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- New Scheduling Fields
    scheduled_start TIMESTAMP NULL,
    scheduled_end TIMESTAMP NULL,
    teacher_approved BOOLEAN DEFAULT FALSE,
    learner_approved BOOLEAN DEFAULT FALSE,
    
    FOREIGN KEY (teacher_id) REFERENCES users(user_id),
    FOREIGN KEY (learner_id) REFERENCES users(user_id),
    FOREIGN KEY (skill_taught) REFERENCES skills(skill_id),
    FOREIGN KEY (skill_learned) REFERENCES skills(skill_id)
);

CREATE TABLE messages (
    message_id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT NOT NULL,
    sender_id INT NOT NULL,
    content TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES barter_transactions(transaction_id),
    FOREIGN KEY (sender_id) REFERENCES users(user_id)
);

CREATE TABLE ratings (
    rating_id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT NOT NULL,
    rater_id INT NOT NULL,
    ratee_id INT NOT NULL,
    score INT NOT NULL CHECK (score BETWEEN 1 AND 5),
    feedback TEXT,
    FOREIGN KEY (transaction_id) REFERENCES barter_transactions(transaction_id),
    FOREIGN KEY (rater_id) REFERENCES users(user_id),
    FOREIGN KEY (ratee_id) REFERENCES users(user_id)
);

CREATE TABLE certificates (
    certificate_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    skill_id INT NOT NULL,
    blockchain_hash VARCHAR(255) NOT NULL,
    ipfs_url VARCHAR(255),
    issued_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE credit_ledger (
    ledger_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    credit_change DECIMAL(10, 2) NOT NULL,
    reason VARCHAR(255),
    transaction_ref VARCHAR(255),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- Trigger for credit updates after transaction completion
DELIMITER //
CREATE TRIGGER update_credits_after_transaction
AFTER UPDATE ON barter_transactions
FOR EACH ROW
BEGIN
    IF NEW.status = 'completed' AND OLD.status != 'completed' THEN
        -- Default to 1 hour credit if time calc fails, else duration based
        INSERT INTO credit_ledger (user_id, credit_change, reason, transaction_ref)
        VALUES (NEW.teacher_id, 1.0, 'Teaching session completed', CONCAT('TXN_', NEW.transaction_id));
        
        INSERT INTO credit_ledger (user_id, credit_change, reason, transaction_ref)
        VALUES (NEW.learner_id, -1.0, 'Learning session completed', CONCAT('TXN_', NEW.transaction_id));
    END IF;
END;
//
DELIMITER ;