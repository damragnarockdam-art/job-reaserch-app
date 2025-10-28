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
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'your-email@gmail.com'# config.py
import os
from dotenv import load_dotenv

# Load environment variables from .env file
basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    # --- Flask Core Settings ---
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess-this-secret-key'
    
    # --- Database Configuration ---
    # Use PyMySQL driver for MySQL/MariaDB with Flask-SQLAlchemy
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{os.environ.get('MYSQL_USER', 'root')}:"
        f"{os.environ.get('MYSQL_PASSWORD')}@"
        f"{os.environ.get('MYSQL_HOST', 'localhost')}/"
        f"{os.environ.get('MYSQL_DB', 'printing_management')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # Disable signal overhead
    
    # --- Upload Configuration ---
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # --- Mail Settings ---
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.googlemail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER')