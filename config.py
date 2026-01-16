# config.py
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
        f"{os.environ.get('MYSQL_PASSWORD', '1234567890.')}@" # Provide default password if not in .env
        f"{os.environ.get('MYSQL_HOST', 'localhost')}:"
        f"{os.environ.get('MYSQL_PORT', '3306')}/" # Add port, defaulting to 3306
        f"{os.environ.get('MYSQL_DB', 'printing_management')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # Disable signal overhead to prevent warnings

    # --- Upload Configuration ---
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

    # --- Mail Settings ---
    # Use environment variables for email settings, with defaults
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.googlemail.com') # Default to Gmail
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') # Your email address
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') # Your app password (for Gmail)
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') # Default sender email
