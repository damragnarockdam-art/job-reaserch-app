import os

class Config:
    # Database configuration
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'  # Replace with your MariaDB username
    MYSQL_PASSWORD = '1234567890.'  # Replace with your MariaDB password
    MYSQL_DB = 'printing_management'
    MYSQL_CURSORCLASS = 'DictCursor'
    
    # Secret key for sessions
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'my-super-secret-key-for-testing'
    
    # Upload configuration
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # Email configuration (for notifications)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or 'your-email@gmail.com'  # Replace with your email
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or 'your-app-password'  # Replace with your app password
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'your-email@gmail.com'