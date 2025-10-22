# Printing Management System

A Flask-based web application for managing printing orders, customers, and agents with a MariaDB backend.

## Features

- Customer registration and login
- Agent login and order management
- Admin dashboard
- Order tracking and status updates
- File upload for printing jobs
- Order history and search functionality
- Secure password handling with Werkzeug
- Database logging for all actions

## Prerequisites

- Python 3.8 or higher
- MariaDB 10.4 or higher
- pip (Python package installer)

## Installation

1. **Clone the repository**
   ```bash
   git clone <your-repository-url>
   cd printing_management_system
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   
   On Windows:
   ```bash
   venv\Scripts\activate
   ```
   
   On macOS/Linux:
   ```bash
   source venv/bin/activate
   ```

4. **Install required packages**
   ```bash
   pip install -r requirements.txt
   ```

5. **Set up the database**
   
   Connect to MariaDB as root:
   ```bash
   mysql -u root -p
   ```
   
   Create the database and user:
   ```sql
   CREATE DATABASE printing_management;
   CREATE USER 'printing_user'@'localhost' IDENTIFIED BY 'secure_password123';
   GRANT ALL PRIVILEGES ON printing_management.* TO 'printing_user'@'localhost';
   FLUSH PRIVILEGES;
   EXIT;
   ```

6. **Configure the application**
   
   Update the `config.py` file with your database credentials if needed:
   ```python
   SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://printing_user:secure_password123@localhost/printing_management'
   ```

7. **Run the application**
   ```bash
   python app.py
   ```

## Default Credentials

- **Customer**: 
  - Email: `customer@example.com`
  - Password: `customer123`
  
- **Agent**: 
  - Email: `agent@example.com`
  - Password: `agent123`
  
- **Admin**: 
  - Email: `admin@example.com`
  - Password: `admin123`

## Project Structure

```
printing_management_system/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── database.py            # Database models and functions
├── requirements.txt       # Python dependencies
├── static/                # CSS, JavaScript, and images
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── script.js
│   └── images/
│       └── logo.png
└── templates/             # HTML templates
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── customer/
    │   ├── dashboard.html
    │   └── orders.html
    ├── agent/
    │   ├── dashboard.html
    │   └── orders.html
    └── admin/
        ├── dashboard.html
        └── reports.html
```

## Usage

1. After starting the application, visit `http://localhost:5000`
2. Register as a new customer or use the default credentials
3. Customers can submit printing orders
4. Agents can manage orders and update their status
5. Admins can view reports and manage the system

## Security Features

- Passwords are hashed using Werkzeug's security functions
- Session management for user authentication
- SQL injection prevention through SQLAlchemy ORM
- Input validation and sanitization

## Development

To run the application in debug mode:
```bash
export FLASK_ENV=development
python app.py
```

## Troubleshooting

- If you encounter database connection issues, verify your MariaDB service is running and credentials are correct
- Make sure the virtual environment is activated before running the application
- Check that all requirements from `requirements.txt` are installed

## License

This project is licensed under the MIT License - see the LICENSE file for details.
```

This README provides comprehensive information about your printing management system, including setup instructions, default credentials, project structure, and usage guidelines. You can customize it further based on any specific details about your project that I might have missed.