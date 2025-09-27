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
drop table databasecred;
CREATE TABLE DatabaseCred (
    connection_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    connection_name VARCHAR(255) NOT NULL,
    db_host_encrypted BLOB NOT NULL,
    db_user_encrypted BLOB NOT NULL,
    db_password_encrypted BLOB NOT NULL,
    db_name_encrypted BLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(user_id)
);