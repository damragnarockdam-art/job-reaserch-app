import os

class Config:
    # Database configuration
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'  # This is your MariaDB username
    MYSQL_PASSWORD = '1234567890.'  # Replace with your MariaDB password
    MYSQL_DB = 'printing_management'
    MYSQL_CURSORCLASS = 'DictCursor'
    
    # Secret key for sessions
    SECRET_KEY = 'my-super-secret-key-for-testing'

    
    # Upload configuration
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size