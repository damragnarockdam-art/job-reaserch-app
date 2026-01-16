from flask_mysqldb import MySQL
from flask import Flask

def init_db(app):
    mysql = MySQL(app)
    return mysql

def create_tables(mysql):
    cursor = mysql.connection.cursor()
    
    # Create customers table with reset token columns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(255) NOT NULL,
            phone VARCHAR(20),
            email VARCHAR(255) UNIQUE NOT NULL,
            customer_code VARCHAR(5) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            bw_quota_total INT DEFAULT 1000,
            color_quota_total INT DEFAULT 100,
            bw_quota_used INT DEFAULT 0,
            color_quota_used INT DEFAULT 0,
            reset_token VARCHAR(255) NULL,
            reset_token_expires DATETIME NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    ''')
    
    # Create agents table with reset token columns
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS agents (
            agent_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(255) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            phone VARCHAR(20),
            agent_code VARCHAR(6) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            reset_token VARCHAR(255) NULL,
            reset_token_expires DATETIME NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
    ''')
    
    # Create orders table (unchanged)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            order_id INT AUTO_INCREMENT PRIMARY KEY,
            order_code VARCHAR(4) UNIQUE NOT NULL,
            customer_id INT,
            agent_id INT NULL,
            file_path VARCHAR(500),
            num_copies_bw INT DEFAULT 0,
            num_copies_color INT DEFAULT 0,
            is_double_sided BOOLEAN DEFAULT FALSE,
            orientation ENUM('portrait', 'landscape') DEFAULT 'portrait',
            sheet_size VARCHAR(10) DEFAULT 'A4',
            comments TEXT,
            status ENUM('pending', 'confirmed', 'in_progress', 'completed', 'canceled', 'cancellation_requested') DEFAULT 'pending',
            order_name VARCHAR(255),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
        )
    ''')
    
    # Create logs table (unchanged)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            log_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            user_type ENUM('customer', 'agent', 'admin'),
            action VARCHAR(255) NOT NULL,
            target_entity VARCHAR(100),
            target_id INT,
            details TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    mysql.connection.commit()
    cursor.close()