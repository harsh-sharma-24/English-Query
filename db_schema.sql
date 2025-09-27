USE queryapp_db;

CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE UserFiles (
    file_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    file_name VARCHAR(255),
    table_name VARCHAR(255),
    upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    table_schema TEXT,
    file_url TEXT,  -- The required new column
    FOREIGN KEY (user_id) REFERENCES Users(user_id)
);
CREATE TABLE DatabaseCred (
	user_id INT PRIMARY KEY,
    DB_HOST VARCHAR(100) NOT NULL,
    DB_USER VARCHAR(100) NOT NULL,
    DB_PASSWORD VARCHAR(100) NOT NULL,
    DB_NAME VARCHAR(100) NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id)
    );