# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory, send_file
from config import Config
# Removed direct database import as we'll use ORM
# from database import init_db, create_tables
from utils.auth import hash_password, verify_password, generate_random_code, generate_order_code, generate_customer_code, generate_agent_code
import os
import uuid
import csv
from werkzeug.utils import secure_filename
from captcha.image import ImageCaptcha
import random
import io
import base64
from flask_mail import Mail, Message
# --- New Imports for Enhanced Features ---
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, TextAreaField, SelectField, IntegerField, BooleanField, SubmitField, TelField, EmailField
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, EqualTo
from flask_bcrypt import Bcrypt
from sqlalchemy import func, or_, and_, text # Added 'text' for raw queries if needed
from datetime import datetime, timedelta
import re
import json # Added for import_orders
# --- End of New Imports ---

# --- Initialize Extensions ---
# These instances will be initialized with the app later
db = SQLAlchemy()  # This MUST be done OUTSIDE the factory function
migrate = Migrate()
mail = Mail()
bcrypt = Bcrypt()
login_manager = LoginManager()
# --- End of Extension Initialization ---

# --- Define Models at the Module Level ---
# They will be bound to the app's db instance later via init_app
from flask_login import UserMixin

class Customer(db.Model, UserMixin):
    __tablename__ = 'customers'
    customer_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100), unique=True, nullable=False)
    customer_code = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False) # Hashed password
    # Quota fields
    bw_quota_total = db.Column(db.Integer, default=1000)
    color_quota_total = db.Column(db.Integer, default=100)
    bw_quota_used = db.Column(db.Integer, default=0)
    color_quota_used = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reset_token = db.Column(db.String(255), nullable=True) # For password reset
    reset_token_expires = db.Column(db.DateTime, nullable=True) # For password reset
    # Relationship to Orders
    orders = db.relationship('Order', backref='customer', lazy=True)

    def get_id(self):
        return str(self.customer_id)

class Agent(db.Model, UserMixin):
    __tablename__ = 'agents'
    agent_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100), unique=True, nullable=False)
    agent_code = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False) # Hashed password
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reset_token = db.Column(db.String(255), nullable=True) # For password reset
    reset_token_expires = db.Column(db.DateTime, nullable=True) # For password reset
    # Relationship to Orders
    orders = db.relationship('Order', backref='agent', lazy=True)

    def get_id(self):
        return str(self.agent_id)

class Order(db.Model):
    __tablename__ = 'orders'
    order_id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(20), unique=True, nullable=False)
    order_name = db.Column(db.String(100), default='Untitled Order') # Added order_name field
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id'), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey('agents.agent_id'), nullable=True) # Nullable if unassigned
    file_path = db.Column(db.String(255)) # Path to uploaded file
    num_copies_bw = db.Column(db.Integer, default=0)
    num_copies_color = db.Column(db.Integer, default=0)
    is_double_sided = db.Column(db.Boolean, default=False)
    orientation = db.Column(db.String(10), default='portrait') # portrait, landscape
    sheet_size = db.Column(db.String(10), default='A4') # A3, A4, A5, etc.
    comments = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending') # pending, confirmed, in_progress, completed, canceled, cancellation_requested
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Log(db.Model):
    __tablename__ = 'logs'
    log_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False) # Can be customer_id or agent_id
    user_type = db.Column(db.String(20), nullable=False) # customer, agent, admin
    action = db.Column(db.String(100), nullable=False)
    target_entity = db.Column(db.String(50)) # customer, agent, order
    target_id = db.Column(db.Integer) # ID of the target entity
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# --- Utility Functions ---
def generate_captcha():
    """Generate a simple numeric captcha."""
    return str(random.randint(1000, 9999))

def log_action(user_id, user_type, action, target_entity=None, target_id=None, details=None):
    """Log user actions for traceability"""
    log_entry = Log(
        user_id=user_id,
        user_type=user_type,
        action=action,
        target_entity=target_entity,
        target_id=target_id,
        details=details
    )
    db.session.add(log_entry)
    db.session.commit()

def send_email(to, subject, template):
    """Send email notification"""
    # This function should use Flask-Mail to send emails
    # For now, we'll just print to console as a placeholder
    print(f"SEND EMAIL: To: {to}, Subject: {subject}")
    return True

def allowed_file(filename):
    """Check if file type is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'csv', 'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}

# --- Application Factory ---
def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # --- Initialize Extensions WITH the app ---
    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = 'Please log in to access this page.'

    # --- Configure Upload Folder ---
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'temp'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'orders'), exist_ok=True)

    # --- Flask-Login User Loader Callback ---
    @login_manager.user_loader
    def load_user(user_id):
        # Import models here to avoid circular imports
        # Models are defined at the module level now
        # Try loading as Customer first
        user = db.session.get(Customer, int(user_id)) # Use db.session.get for primary key lookup
        if user:
            return user
        # If not found, try Agent
        user = db.session.get(Agent, int(user_id))
        if user:
            return user
        # For admin, we'll use a simple check (in real app, use proper admin table)
        # This is a placeholder - you might need to adjust this based on your admin implementation
        return None

    @app.route('/')
    def index():
        if 'user_id' in session:
            if session['user_type'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif session['user_type'] == 'agent':
                return redirect(url_for('agent_dashboard'))
            elif session['user_type'] == 'customer':
                return redirect(url_for('customer_dashboard'))
        return redirect(url_for('login'))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form['email']
            password = request.form['password']
            captcha_input = request.form.get('captcha')
            captcha_session = session.get('captcha')

            # Verify captcha
            if not captcha_input or captcha_input != captcha_session:
                flash('Invalid captcha', 'error')
                session['captcha'] = generate_captcha()  # Regenerate captcha
                return render_template('auth/login.html', captcha_text=session['captcha'])

            # --- Use ORM to find users ---
            customer = Customer.query.filter_by(email=email).first()
            if customer and verify_password(password, customer.password):
                session['user_id'] = customer.customer_id
                session['user_type'] = 'customer'
                session['full_name'] = customer.full_name
                log_action(customer.customer_id, 'customer', 'login', 'customer', customer.customer_id)
                return redirect(url_for('customer_dashboard'))

            # Check if user exists in agents table
            agent = Agent.query.filter_by(email=email).first()
            if agent and verify_password(password, agent.password):
                session['user_id'] = agent.agent_id
                session['user_type'] = 'agent'
                session['full_name'] = agent.full_name
                log_action(agent.agent_id, 'agent', 'login', 'agent', agent.agent_id)
                return redirect(url_for('agent_dashboard'))

            # For admin, we'll use a simple check (in real app, use proper admin table)
            if email == 'admin@example.com' and password == 'admin123':
                session['user_id'] = 1
                session['user_type'] = 'admin'
                session['full_name'] = 'Admin'
                log_action(1, 'admin', 'login', 'admin', 1)
                return redirect(url_for('admin_dashboard'))

            flash('Invalid email or password', 'error')
            # Don't log failed attempts to avoid the error

        # Generate new captcha for GET request
        captcha_text = generate_captcha()
        session['captcha'] = captcha_text
        return render_template('auth/login.html', captcha_text=captcha_text)

    @app.route('/captcha')
    def captcha():
        captcha_text = generate_captcha()
        session['captcha'] = captcha_text
        image = ImageCaptcha()
        data = image.generate(captcha_text)
        # Convert to base64 for embedding in HTML
        img_stream = io.BytesIO(data.getvalue())
        img_stream.seek(0)
        # For the template, we'll pass the captcha text to be displayed
        return redirect(url_for('login'))

    @app.route('/forgot_password', methods=['GET', 'POST'])
    def forgot_password():
        if request.method == 'POST':
            email = request.form.get('email')
            if not email:
                flash('Please enter your email address.', 'error')
                return render_template('auth/forgot_password.html')

            # --- Use ORM to find users ---
            customer = Customer.query.filter_by(email=email).first()
            if customer:
                # Generate a password reset token (in a real app, use a more secure method)
                import secrets
                reset_token = secrets.token_urlsafe(32) # More secure token generation
                # Store the token in the database
                customer.reset_token = reset_token
                customer.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
                db.session.commit()

                # Send password reset email
                reset_link = url_for('reset_password', token=reset_token, _external=True)
                email_content = f"""
                <h3>Password Reset Request</h3>
                <p>Hello {customer.full_name},</p>
                <p>You have requested a password reset for your Printing Management account.</p>
                <p>Click the link below to reset your password:</p>
                <p><a href="{reset_link}">{reset_link}</a></p>
                <p>This link will expire in 1 hour.</p>
                <p>If you did not request this, please ignore this email.</p>
                """

                if send_email(customer.email, 'Password Reset Request', email_content):
                    flash('Password reset instructions have been sent to your email.', 'success')
                    log_action(customer.customer_id, 'customer', 'password_reset_requested', 'customer', customer.customer_id, f"Password reset requested for customer {customer.email}")
                else:
                    flash('Error sending password reset email. Please try again later.', 'error')
                    log_action(customer.customer_id, 'customer', 'password_reset_email_failed', 'customer', customer.customer_id, f"Failed to send password reset email to {customer.email}")
                return redirect(url_for('login'))

            # Check if user exists in agents table
            agent = Agent.query.filter_by(email=email).first()
            if agent:
                # Generate a password reset token (in a real app, use a more secure method)
                import secrets
                reset_token = secrets.token_urlsafe(32) # More secure token generation
                # Store the token in the database
                agent.reset_token = reset_token
                agent.reset_token_expires = datetime.utcnow() + timedelta(hours=1)
                db.session.commit()

                # Send password reset email
                reset_link = url_for('reset_password', token=reset_token, _external=True)
                email_content = f"""
                <h3>Password Reset Request</h3>
                <p>Hello {agent.full_name},</p>
                <p>You have requested a password reset for your Printing Management account.</p>
                <p>Click the link below to reset your password:</p>
                <p><a href="{reset_link}">{reset_link}</a></p>
                <p>This link will expire in 1 hour.</p>
                <p>If you did not request this, please ignore this email.</p>
                """

                if send_email(agent.email, 'Password Reset Request', email_content):
                    flash('Password reset instructions have been sent to your email.', 'success')
                    log_action(agent.agent_id, 'agent', 'password_reset_requested', 'agent', agent.agent_id, f"Password reset requested for agent {agent.email}")
                else:
                    flash('Error sending password reset email. Please try again later.', 'error')
                    log_action(agent.agent_id, 'agent', 'password_reset_email_failed', 'agent', agent.agent_id, f"Failed to send password reset email to {agent.email}")
                return redirect(url_for('login'))

            # For admin, we'll use a simple check (in real app, use proper admin table)
            if email == 'admin@example.com':
                # Generate a password reset token (in a real app, use a more secure method)
                import secrets
                reset_token = secrets.token_urlsafe(32) # More secure token generation
                # In a real app, you'd store this token in a secure way
                # For now, we'll just send the email with a generic message
                reset_link = url_for('reset_password', token=reset_token, _external=True)
                email_content = f"""
                <h3>Password Reset Request</h3>
                <p>Hello Admin,</p>
                <p>You have requested a password reset for your Printing Management account.</p>
                <p>Click the link below to reset your password:</p>
                <p><a href="{reset_link}">{reset_link}</a></p>
                <p>This link will expire in 1 hour.</p>
                <p>If you did not request this, please ignore this email.</p>
                """

                if send_email(email, 'Password Reset Request', email_content):
                    flash('Password reset instructions have been sent to your email.', 'success')
                    log_action(1, 'admin', 'password_reset_requested', 'admin', 1, f"Password reset requested for admin {email}")
                else:
                    flash('Error sending password reset email. Please try again later.', 'error')
                    log_action(1, 'admin', 'password_reset_email_failed', 'admin', 1, f"Failed to send password reset email to {email}")
                return redirect(url_for('login'))

            flash('If an account exists for that email, a password reset link has been sent.', 'info')
            log_action(None, 'unknown', 'password_reset_requested', 'user', None, f"Password reset requested for unknown email: {email}")

        return render_template('auth/forgot_password.html')

    @app.route('/reset_password/<token>', methods=['GET', 'POST'])
    def reset_password(token):
        if request.method == 'POST':
            # Get the new password from the form
            new_password = request.form.get('password')
            # Hash the new password
            hashed_password = hash_password(new_password)

            # --- Use ORM to find user by token ---
            customer = Customer.query.filter_by(reset_token=token).filter(Customer.reset_token_expires > datetime.utcnow()).first()
            if customer:
                # Update password for customer
                customer.password = hashed_password
                customer.reset_token = None
                customer.reset_token_expires = None
                db.session.commit()
                flash('Password reset successfully', 'success')
                return redirect(url_for('login'))

            # Check if token exists in agents table and is not expired
            agent = Agent.query.filter_by(reset_token=token).filter(Agent.reset_token_expires > datetime.utcnow()).first()
            if agent:
                # Update password for agent
                agent.password = hashed_password
                agent.reset_token = None
                agent.reset_token_expires = None
                db.session.commit()
                flash('Password reset successfully', 'success')
                return redirect(url_for('login'))

            flash('Invalid or expired token', 'error')
            return redirect(url_for('forgot_password'))

        # GET request - show the reset password form
        return render_template('auth/reset_password.html', token=token)

    @app.route('/logout')
    def logout():
        if 'user_id' in session:
            log_action(session['user_id'], session['user_type'], 'logout', session['user_type'], session['user_id'])
        session.clear()
        return redirect(url_for('login'))

    # Customer routes
    @app.route('/customer/dashboard')
    def customer_dashboard():
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))
        # Get pagination, search, and sort parameters
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '')
        sort_by = request.args.get('sort_by', 'created_at')
        sort_order = request.args.get('sort_order', 'desc')
        # --- Use ORM to get data ---
        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        # Build query for pending orders with search and sort
        pending_query = Order.query.filter_by(customer_id=customer.customer_id).filter(Order.status.in_(['pending', 'confirmed', 'in_progress', 'cancellation_requested']))
        # Build query for all orders with search and sort
        all_query = Order.query.filter_by(customer_id=customer.customer_id)

        # Add search functionality
        if search:
            pending_query = pending_query.filter(or_(Order.order_code.contains(search), Order.order_name.contains(search)))
            all_query = all_query.filter(or_(Order.order_code.contains(search), Order.order_name.contains(search)))

        # Add sorting
        valid_sort_columns = [Order.created_at, Order.num_copies_bw, Order.num_copies_color]
        if sort_by in [col.name for col in valid_sort_columns]:
             sort_column = getattr(Order, sort_by)
             if sort_order == 'desc':
                 all_query = all_query.order_by(sort_column.desc())
                 pending_query = pending_query.order_by(sort_column.desc())
             else:
                 all_query = all_query.order_by(sort_column.asc())
                 pending_query = pending_query.order_by(sort_column.asc())
        else:
             all_query = all_query.order_by(Order.created_at.desc())
             pending_query = pending_query.order_by(Order.created_at.desc())

        # Get pending orders
        pending_orders = pending_query.all()
        # Get all orders for pagination
        all_orders_paginated = all_query.paginate(page=page, per_page=10, error_out=False)
        all_orders = all_orders_paginated.items
        total_pages = all_orders_paginated.pages
        total_orders = all_orders_paginated.total

        return render_template('customer/dashboard.html',
                              customer=customer,
                              pending_orders=pending_orders,
                              all_orders=all_orders,
                              page=page,
                              total_pages=total_pages,
                              search=search,
                              sort_by=sort_by,
                              sort_order=sort_order,
                              total_orders=total_orders)

    @app.route('/customer/orders')
    def customer_orders():
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))
        # Get pagination, search, and sort parameters
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '').strip()
        sort_by = request.args.get('sort_by', 'created_at') # Default sort column
        sort_order = request.args.get('sort_order', 'desc') # Default sort order
        # --- Use ORM to get data ---
        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        # Build base query
        base_query = Order.query.filter_by(customer_id=customer.customer_id)

        # Add search filter
        if search:
            base_query = base_query.filter(or_(Order.order_code.contains(search), Order.order_name.contains(search)))

        # Add sorting
        valid_sort_columns = [Order.created_at, Order.order_code, Order.num_copies_bw, Order.num_copies_color]
        if sort_by in [col.name for col in valid_sort_columns]:
             sort_column = getattr(Order, sort_by)
             if sort_order.lower() == 'desc':
                 base_query = base_query.order_by(sort_column.desc())
             else:
                 base_query = base_query.order_by(sort_column.asc())
        else:
             base_query = base_query.order_by(Order.created_at.desc()) # Default sorting

        # Add pagination
        per_page = 10
        orders_paginated = base_query.paginate(page=page, per_page=per_page, error_out=False)
        orders = orders_paginated.items
        total_pages = orders_paginated.pages
        total_orders = orders_paginated.total

        return render_template('customer/orders.html',
                              orders=orders,
                              page=page,
                              total_pages=total_pages,
                              search=search,
                              sort_by=sort_by,
                              sort_order=sort_order,
                              total_orders=total_orders)

    @app.route('/customer/place_order', methods=['GET', 'POST'])
    def place_order():
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))

        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        if request.method == 'POST':
            # Get form data
            file = request.files.get('file')
            num_copies = int(request.form['num_copies'])
            print_type = request.form['print_type']
            side_type = request.form.get('side_type', 'single')
            orientation = request.form.get('orientation', 'portrait')
            sheet_size = request.form.get('sheet_size', 'A4')
            comments = request.form.get('comments', '')
            # Check quotas
            # Calculate required quota
            if print_type == 'color':
                required_color = num_copies
                required_bw = 0
            else:
                required_color = 0
                required_bw = num_copies
            # Check if quota is sufficient
            if (customer.bw_quota_used + required_bw > customer.bw_quota_total or
                customer.color_quota_used + required_color > customer.color_quota_total):
                flash('Not enough quota to place this order', 'error')
                log_action(session['user_id'], 'customer', 'order_placement_failed', 'order', None, f"Insufficient quota: needed {required_bw} BW and {required_color} Color")
                return redirect(url_for('place_order'))
            # Save file if uploaded
            file_path = None
            if file and file.filename != '':
                filename = f"{uuid.uuid4()}_{file.filename}"
                file_path = f"static/uploads/orders/{filename}"
                os.makedirs(os.path.dirname(file_path), exist_ok=True)  # Create directory if it doesn't exist
                file.save(file_path)
            # Generate order code
            order_code = generate_order_code()
            # Create order object
            new_order = Order(
                order_code=order_code,
                customer_id=customer.customer_id,
                file_path=file_path,
                num_copies_bw=required_bw if print_type == 'black' else 0,
                num_copies_color=required_color if print_type == 'color' else 0,
                is_double_sided=side_type == 'double',
                orientation=orientation,
                sheet_size=sheet_size,
                comments=comments,
                status='pending'
            )
            # Add to session and commit
            db.session.add(new_order)
            db.session.commit()
            # Update customer quota usage
            customer.bw_quota_used += required_bw if print_type == 'black' else 0
            customer.color_quota_used += required_color if print_type == 'color' else 0
            db.session.commit()
            # Send notification to admin
            admin_email_content = f"""
            <h3>New Order Placed</h3>
            <p><strong>Customer:</strong> {customer.full_name}</p>
            <p><strong>Email:</strong> {customer.email}</p>
            <p><strong>Order Code:</strong> {order_code}</p>
            <p><strong>Number of Copies (BW):</strong> {required_bw if print_type == 'black' else 0}</p>
            <p><strong>Number of Copies (Color):</strong> {required_color if print_type == 'color' else 0}</p>
            <p><strong>Status:</strong> Pending</p>
            <p>Please log in to assign an agent to this order.</p>
            """
            # In a real app, you'd get admin email from database
            send_email('admin@example.com', 'New Order Placed', admin_email_content)
            # Check quota and send warning if needed
            check_quota_and_notify(customer.customer_id)
            flash('Order placed successfully', 'success')
            log_action(session['user_id'], 'customer', 'order_placed', 'order', new_order.order_id, f"Order {order_code} placed by customer")
            return redirect(url_for('customer_dashboard'))
        return render_template('customer/place_order.html')

    @app.route('/customer/request_quota_refill', methods=['POST'])
    def request_quota_refill():
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))
        bw_amount = request.form.get('bw_amount', type=int, default=0)
        color_amount = request.form.get('color_amount', type=int, default=0)
        # In a real app, this would send an email to admin
        # For now, just show a flash message
        flash('Quota refill request sent to administrator', 'success')
        return redirect(url_for('customer_dashboard'))

    @app.route('/customer/rename_order/<int:order_id>', methods=['POST'])
    def rename_order(order_id):
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))

        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        order = db.session.get(Order, order_id)
        if not order or order.customer_id != customer.customer_id:
            flash('Order not found or unauthorized', 'error')
            return redirect(url_for('customer_orders'))

        new_name = request.form.get('order_name')
        order.order_name = new_name
        db.session.commit()
        flash('Order renamed successfully', 'success')
        return redirect(url_for('customer_orders'))

    @app.route('/customer/duplicate_order/<int:order_id>')
    def duplicate_order(order_id):
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))

        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        original_order = db.session.get(Order, order_id)
        if not original_order or original_order.customer_id != customer.customer_id:
            flash('Order not found or unauthorized', 'error')
            return redirect(url_for('customer_dashboard'))

        # Create a new order with same details but new order code
        new_order_code = generate_order_code()
        new_order = Order(
                order_code=new_order_code,
                customer_id=customer.customer_id,
                file_path=original_order.file_path, # Copy file path
                num_copies_bw=original_order.num_copies_bw,
                num_copies_color=original_order.num_copies_color,
                is_double_sided=original_order.is_double_sided,
                orientation=original_order.orientation,
                sheet_size=original_order.sheet_size,
                comments=original_order.comments,
                status='pending', # New order starts as pending
                order_name=f"Copy of {original_order.order_name or original_order.order_code}"
        )
        db.session.add(new_order)
        db.session.commit()
        flash('Order duplicated successfully', 'success')
        return redirect(url_for('customer_dashboard'))

    @app.route('/customer/cancel_order/<int:order_id>')
    def cancel_order(order_id):
        if 'user_id' not in session or session['user_type'] != 'customer':
            return redirect(url_for('login'))

        customer = db.session.get(Customer, session['user_id'])
        if not customer:
             return redirect(url_for('login')) # Customer not found, log out

        order = db.session.get(Order, order_id)
        if not order or order.customer_id != customer.customer_id:
            flash('Order not found or unauthorized', 'error')
            return redirect(url_for('customer_dashboard'))

        if order.status == 'confirmed':
            # Change to cancellation requested instead of canceling directly
            order.status = 'cancellation_requested'
            db.session.commit()
            flash('Cancellation request sent to agent', 'success')
        elif order.status in ['pending']:
            # Directly cancel pending orders
            order.status = 'canceled'
            db.session.commit()
            flash('Order canceled successfully', 'success')
        else:
            flash('Cannot cancel this order in its current status', 'error')
        return redirect(url_for('customer_dashboard'))

    def check_quota_and_notify(customer_id):
        """Check if customer quota is below 20% and send notification"""
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return # Customer not found

        # Check BW quota
        if customer.bw_quota_total > 0:
            bw_percent_remaining = ((customer.bw_quota_total - customer.bw_quota_used) / customer.bw_quota_total) * 100
            if bw_percent_remaining <= 20:
                # Send warning email
                email_content = f"""
                <h3>Quota Warning</h3>
                <p><strong>Customer:</strong> {customer.full_name}</p>
                <p><strong>Black & White Quota:</strong> {customer.bw_quota_used}/{customer.bw_quota_total} used ({bw_percent_remaining:.1f}% remaining)</p>
                <p>Please consider requesting a quota refill.</p>
                """
                send_email(customer.email, 'Quota Warning - Low BW Quota', email_content)
        # Check Color quota
        if customer.color_quota_total > 0:
            color_percent_remaining = ((customer.color_quota_total - customer.color_quota_used) / customer.color_quota_total) * 100
            if color_percent_remaining <= 20:
                # Send warning email
                email_content = f"""
                <h3>Quota Warning</h3>
                <p><strong>Customer:</strong> {customer.full_name}</p>
                <p><strong>Color Quota:</strong> {customer.color_quota_used}/{customer.color_quota_total} used ({color_percent_remaining:.1f}% remaining)</p>
                <p>Please consider requesting a quota refill.</p>
                """
                send_email(customer.email, 'Quota Warning - Low Color Quota', email_content)

    # Agent routes
    @app.route('/agent/dashboard')
    def agent_dashboard():
        if 'user_id' not in session or session['user_type'] != 'agent':
            return redirect(url_for('login'))

        agent = db.session.get(Agent, session['user_id'])
        if not agent:
             return redirect(url_for('login')) # Agent not found, log out

        # Get assigned orders
        assigned_orders = Order.query.filter_by(agent_id=agent.agent_id).filter(Order.status.in_(['confirmed', 'in_progress'])).order_by(Order.created_at.desc()).limit(5).all()
        # Get completed orders
        completed_orders = Order.query.filter_by(agent_id=agent.agent_id).filter_by(status='completed').order_by(Order.created_at.desc()).limit(5).all()
        return render_template('agent/dashboard.html', agent=agent, assigned_orders=assigned_orders, completed_orders=completed_orders)

    @app.route('/agent/orders')
    def agent_orders():
        if 'user_id' not in session or session['user_type'] != 'agent':
            return redirect(url_for('login'))
        # Get pagination, search, and sort parameters
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '')
        sort_by = request.args.get('sort_by', 'created_at')
        sort_order = request.args.get('sort_order', 'desc')

        agent = db.session.get(Agent, session['user_id'])
        if not agent:
             return redirect(url_for('login')) # Agent not found, log out

        # Build query with search and sort
        query = Order.query.join(Customer).filter(Order.agent_id == agent.agent_id)
        # Add search functionality
        if search:
            query = query.filter(or_(Order.order_code.contains(search), Order.order_name.contains(search), Customer.full_name.contains(search)))

        # Add sorting
        valid_sort_columns = [Order.created_at, Order.num_copies_bw, Order.num_copies_color]
        if sort_by in [col.name for col in valid_sort_columns]:
             sort_column = getattr(Order, sort_by)
             if sort_order == 'desc':
                 query = query.order_by(sort_column.desc())
             else:
                 query = query.order_by(sort_column.asc())
        else:
             query = query.order_by(Order.created_at.desc())

        # Get orders paginated
        orders_paginated = query.paginate(page=page, per_page=10, error_out=False)
        orders = orders_paginated.items
        total_pages = orders_paginated.pages
        total_orders = orders_paginated.total

        return render_template('agent/orders.html',
                              orders=orders,
                              page=page,
                              total_pages=total_pages,
                              search=search,
                              sort_by=sort_by,
                              sort_order=sort_order,
                              total_orders=total_orders)

    @app.route('/agent/place_order_for_customer', methods=['GET', 'POST'])
    def agent_place_order_for_customer():
        if 'user_id' not in session or session['user_type'] != 'agent':
            return redirect(url_for('login'))

        agent = db.session.get(Agent, session['user_id'])
        if not agent:
             return redirect(url_for('login')) # Agent not found, log out

        if request.method == 'POST':
            # Get form data
            customer_id = request.form['customer_id']
            file = request.files.get('file')
            num_copies = int(request.form['num_copies'])
            print_type = request.form['print_type']
            side_type = request.form.get('side_type', 'single')
            orientation = request.form.get('orientation', 'portrait')
            sheet_size = request.form.get('sheet_size', 'A4')
            comments = request.form.get('comments', '')
            # Check quotas for the selected customer
            customer = db.session.get(Customer, customer_id)
            if not customer:
                flash('Customer not found', 'error')
                return redirect(url_for('agent_place_order_for_customer'))

            # Calculate required quota
            if print_type == 'color':
                required_color = num_copies
                required_bw = 0
            else:
                required_color = 0
                required_bw = num_copies

            # Check if quota is sufficient
            if (customer.bw_quota_used + required_bw > customer.bw_quota_total or
                customer.color_quota_used + required_color > customer.color_quota_total):
                flash('Not enough quota for selected customer', 'error')
                return redirect(url_for('agent_place_order_for_customer'))

            # Save file if uploaded
            file_path = None
            if file and file.filename != '':
                filename = f"{uuid.uuid4()}_{file.filename}"
                file_path = f"static/uploads/orders/{filename}"
                os.makedirs(os.path.dirname(file_path), exist_ok=True)  # Create directory if it doesn't exist
                file.save(file_path)

            # Generate order code
            order_code = generate_order_code()

            # Create order object for the selected customer, assigned to this agent
            new_order = Order(
                order_code=order_code,
                customer_id=customer.customer_id,
                file_path=file_path,
                num_copies_bw=required_bw if print_type == 'black' else 0,
                num_copies_color=required_color if print_type == 'color' else 0,
                is_double_sided=side_type == 'double',
                orientation=orientation,
                sheet_size=sheet_size,
                comments=comments,
                status='pending',
                agent_id=agent.agent_id # Assign to the current agent
            )
            # Add to session and commit
            db.session.add(new_order)
            db.session.commit()
            flash('Order placed successfully for customer', 'success')
            return redirect(url_for('agent_dashboard'))

        # Get all customers for the dropdown
        customers = Customer.query.order_by(Customer.full_name).all()
        return render_template('agent/place_order_for_customer.html', customers=customers)

    @app.route('/agent/update_order_status/<int:order_id>', methods=['POST'])
    def update_order_status(order_id):
        if 'user_id' not in session or session['user_type'] != 'agent':
            return redirect(url_for('login'))

        agent = db.session.get(Agent, session['user_id'])
        if not agent:
             return redirect(url_for('login')) # Agent not found, log out

        order = db.session.get(Order, order_id)
        if not order or order.agent_id != agent.agent_id:
            flash('Unauthorized access to this order', 'error')
            return redirect(url_for('agent_dashboard'))

        new_status = request.form.get('status')
        # Validate that the order belongs to this agent and status is valid
        valid_statuses = ['confirmed', 'in_progress', 'completed']
        if new_status not in valid_statuses:
            flash('Invalid status', 'error')
            return redirect(url_for('agent_dashboard'))

        # Update order status
        order.status = new_status
        db.session.commit()
        # Send notification to customer
        customer_email_content = f"""
        <h3>Order Status Updated</h3>
        <p><strong>Order Code:</strong> {order.order_code}</p>
        <p><strong>New Status:</strong> {new_status.title()}</p>
        <p><strong>Previous Status:</strong> {order.status.title()}</p>
        <p>Your order status has been updated by the agent.</p>
        """
        send_email(order.customer.email, f'Order {order.order_code} Status Updated', customer_email_content)
        flash('Order status updated successfully', 'success')
        return redirect(url_for('agent_dashboard'))

    @app.route('/agent/cancel_order/<int:order_id>')
    def agent_cancel_order(order_id):
        if 'user_id' not in session or session['user_type'] != 'agent':
            return redirect(url_for('login'))

        agent = db.session.get(Agent, session['user_id'])
        if not agent:
             return redirect(url_for('login')) # Agent not found, log out

        order = db.session.get(Order, order_id)
        if not order or order.agent_id != agent.agent_id:
            flash('Unauthorized access to this order', 'error')
            return redirect(url_for('agent_dashboard'))

        # Check if order belongs to this agent and is confirmed
        if order.status == 'confirmed':
            order.status = 'canceled'
            db.session.commit()
            flash('Order canceled successfully', 'success')
        else:
            flash('Cannot cancel this order', 'error')
        return redirect(url_for('agent_dashboard'))

    # Admin routes
    @app.route('/admin/dashboard')
    def admin_dashboard():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))

        # Get metrics using SQLAlchemy functions
        total_orders = db.session.query(func.count(Order.order_id)).filter(
            func.month(Order.created_at) == func.month(func.current_timestamp()),
            func.year(Order.created_at) == func.year(func.current_timestamp())
        ).scalar()

        canceled_orders = db.session.query(func.count(Order.order_id)).filter(
            Order.status == 'canceled',
            func.month(Order.created_at) == func.month(func.current_timestamp()),
            func.year(Order.created_at) == func.year(func.current_timestamp())
        ).scalar()

        completed_orders = db.session.query(func.count(Order.order_id)).filter(
            Order.status == 'completed',
            func.month(Order.created_at) == func.month(func.current_timestamp()),
            func.year(Order.created_at) == func.year(func.current_timestamp())
        ).scalar()

        # Get new orders (pending)
        new_orders = db.session.query(Order, Customer.full_name.label('customer_name')).join(Customer).filter(Order.status == 'pending').order_by(Order.created_at.asc()).all()

        # Get agents with their order counts (simplified priority logic using ORM)
        agents_with_counts = []
        agents = Agent.query.all()
        for agent in agents:
            agent_counts = {}
            agent_counts['agent_id'] = agent.agent_id
            agent_counts['full_name'] = agent.full_name
            agent_counts['email'] = agent.email
            # Count all orders assigned to this agent
            agent_counts['total_orders'] = db.session.query(func.count(Order.order_id)).filter(Order.agent_id == agent.agent_id).scalar()
            # Count orders in 'in_progress' status
            agent_counts['in_progress_orders'] = db.session.query(func.count(Order.order_id)).filter(Order.agent_id == agent.agent_id, Order.status == 'in_progress').scalar()
            # Count orders in 'confirmed' status
            agent_counts['confirmed_orders'] = db.session.query(func.count(Order.order_id)).filter(Order.agent_id == agent.agent_id, Order.status == 'confirmed').scalar()
            agents_with_counts.append(agent_counts)

        # Sort agents based on priority logic (using Python sort)
        agents_with_counts.sort(key=lambda x: (
            1 if x['total_orders'] >= 50 else 0,  # Prioritize agents with < 50 orders
            x['in_progress_orders'],  # Then by in_progress orders (fewer first)
            x['confirmed_orders']     # Then by confirmed orders (fewer first)
        ))

        # Get all customers for quota management
        customers = Customer.query.all()

        return render_template('admin/dashboard.html', total_orders=total_orders,
                              canceled_orders=canceled_orders, completed_orders=completed_orders,
                              new_orders=new_orders, agents=agents_with_counts, customers=customers)

    @app.route('/admin/orders')
    def admin_orders():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        # Get all orders with joined customer and agent names
        orders = db.session.query(Order, Customer.full_name.label('customer_name'), Agent.full_name.label('agent_name')).outerjoin(Customer).outerjoin(Agent).order_by(Order.created_at.desc()).all()
        return render_template('admin/orders.html', orders=orders)

    @app.route('/admin/agents')
    def admin_agents():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        # Get all agents
        agents = Agent.query.order_by(Agent.created_at.desc()).all()
        # For each agent, get their orders (using relationship if defined)
        # for agent in agents:
        #     agent.orders = Order.query.filter_by(agent_id=agent.agent_id).order_by(Order.created_at.desc()).all()
        return render_template('admin/agents.html', agents=agents)

    @app.route('/admin/customers')
    def admin_customers():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        # Get all customers
        customers = Customer.query.order_by(Customer.created_at.desc()).all()
        # Get all orders to display in customer modals (could be optimized if needed)
        orders = Order.query.order_by(Order.created_at.desc()).all()
        return render_template('admin/customers.html', customers=customers, orders=orders)

    @app.route('/admin/import_customers', methods=['POST'])
    def import_customers():
        print("Import customers route called")  # Debug line
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        print("Session check passed")  # Debug line
        if 'file' not in request.files:
            print("No file in request")  # Debug line
            flash('No file selected', 'error')
            return redirect(url_for('admin_customers'))
        file = request.files['file']
        print(f"File received: {file.filename}")  # Debug line
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('admin_customers'))
        if file and allowed_file(file.filename):
            print("Processing file...")  # Debug line
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp', filename)
            # Create temp directory if it doesn't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            file.save(filepath)
            # Read and process CSV
            try:
                with open(filepath, 'r', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    imported_count = 0
                    skipped_count = 0
                    for row in reader:
                        print(f"Processing row: {row}")  # Debug line
                        # Check if customer already exists by email or customer_code using ORM
                        existing_customer = Customer.query.filter(or_(Customer.email == row['email'], Customer.customer_code == row['customer_code'])).first()
                        if not existing_customer:
                            new_customer = Customer(
                                full_name=row['full_name'],
                                phone=row['phone'],
                                email=row['email'],
                                customer_code=row['customer_code'],
                                password=hash_password(row['password'])  # Hash the password
                            )
                            db.session.add(new_customer)
                            imported_count += 1
                        else:
                            skipped_count += 1
                    db.session.commit() # Commit all changes at once
                    if imported_count > 0:
                        flash(f'Customers imported successfully: {imported_count} added, {skipped_count} skipped (already exist)', 'success')
                    else:
                        flash(f'No new customers imported: {skipped_count} customers already exist', 'info')
            except Exception as e:
                print(f"Error: {str(e)}")  # Debug line
                flash(f'Error importing customers: {str(e)}', 'error')
            os.remove(filepath)  # Clean up temp file
        return redirect(url_for('admin_customers'))

    @app.route('/admin/import_agents', methods=['POST'])
    def import_agents():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(url_for('admin_agents'))
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('admin_agents'))
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp', filename)
            # Create temp directory if it doesn't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            file.save(filepath)
            # Read and process CSV
            try:
                with open(filepath, 'r', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    imported_count = 0
                    skipped_count = 0
                    for row in reader:
                        # Check if agent already exists by email or agent_code using ORM
                        existing_agent = Agent.query.filter(or_(Agent.email == row['email'], Agent.agent_code == row['agent_code'])).first()
                        if not existing_agent:
                            new_agent = Agent(
                                full_name=row['full_name'],
                                email=row['email'],
                                phone=row['phone'],
                                agent_code=row['agent_code'],
                                password=hash_password(row['password'])  # Hash the password
                            )
                            db.session.add(new_agent)
                            imported_count += 1
                        else:
                            skipped_count += 1
                    db.session.commit() # Commit all changes at once
                    if imported_count > 0:
                        flash(f'Agents imported successfully: {imported_count} added, {skipped_count} skipped (already exist)', 'success')
                    else:
                        flash(f'No new agents imported: {skipped_count} agents already exist', 'info')
            except Exception as e:
                flash(f'Error importing agents: {str(e)}', 'error')
            os.remove(filepath)  # Clean up temp file
        return redirect(url_for('admin_agents'))

    @app.route('/admin/import_orders', methods=['POST'])
    def import_orders():
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(url_for('admin_orders'))
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('admin_orders'))
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp', filename)
            # Create temp directory if it doesn't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            file.save(filepath)
            # Read and process CSV
            try:
                with open(filepath, 'r', encoding='utf-8') as csvfile:
                    reader = list(csv.DictReader(csvfile))  # Convert to list to iterate multiple times
                    imported_count = 0
                    skipped_count = 0
                    for row in reader:
                        # Get agent_id and customer_id from codes using ORM
                        agent = Agent.query.filter_by(agent_code=row['agent_code']).first()
                        agent_id = agent.agent_id if agent else None
                        customer = Customer.query.filter_by(customer_code=row['customer_code']).first()
                        customer_id = customer.customer_id if customer else None

                        if agent_id and customer_id:
                            # Parse order details from JSON string
                            try:
                                order_details = json.loads(row['order_details'])
                            except:
                                order_details = {}
                            # Extract details with defaults
                            num_copies_bw = order_details.get('num_copies_bw', 0)
                            num_copies_color = order_details.get('num_copies_color', 0)
                            is_double_sided = order_details.get('is_double_sided', False)
                            orientation = order_details.get('orientation', 'portrait')
                            sheet_size = order_details.get('sheet_size', 'A4')
                            comments = order_details.get('comments', 'Imported order')
                            file_name = order_details.get('file_name', '')
                            status = order_details.get('status', 'pending')
                            # Check if order already exists using ORM
                            existing_order = Order.query.filter_by(order_code=row['order_code']).first()
                            if not existing_order:
                                new_order = Order(
                                    order_code=row['order_code'],
                                    customer_id=customer_id,
                                    agent_id=agent_id,
                                    num_copies_bw=num_copies_bw,
                                    num_copies_color=num_copies_color,
                                    is_double_sided=is_double_sided,
                                    orientation=orientation,
                                    sheet_size=sheet_size,
                                    comments=comments,
                                    status=status
                                )
                                db.session.add(new_order)
                                imported_count += 1
                            else:
                                skipped_count += 1
                        else:
                            skipped_count += 1
                            flash(f"Order {row['order_code']} skipped - agent or customer not found", 'warning')
                    db.session.commit() # Commit all changes at once

                    # Send notifications to assigned agents for newly imported orders (simplified)
                    if imported_count > 0:
                         # Fetch newly imported orders for notification
                         imported_order_codes = [row['order_code'] for row in reader if Order.query.filter_by(order_code=row['order_code']).first()] # Get codes of orders that exist now
                         for order_code in imported_order_codes:
                             order = Order.query.filter_by(order_code=order_code).join(Agent).join(Customer).first()
                             if order:
                                agent_email_content = f"""
                                <h3>New Orders Imported</h3>
                                <p><strong>Order Code:</strong> {order.order_code}</p>
                                <p><strong>Customer:</strong> {order.customer.full_name}</p>
                                <p><strong>Number of Copies (BW):</strong> {order.num_copies_bw}</p>
                                <p><strong>Number of Copies (Color):</strong> {order.num_copies_color}</p>
                                <p><strong>Status:</strong> {order.status.title()}</p>
                                <p>This order was imported and assigned to you.</p>
                                """
                                send_email(order.agent.email, f'Orders Imported - {order.order_code}', agent_email_content)

                    if imported_count > 0:
                        flash(f'Orders imported successfully: {imported_count} added, {skipped_count} skipped (already exist or missing references)', 'success')
                    else:
                        flash(f'No new orders imported: {skipped_count} orders already exist or missing references', 'info')
            except Exception as e:
                flash(f'Error importing orders: {str(e)}', 'error')
            os.remove(filepath)  # Clean up temp file
        return redirect(url_for('admin_orders'))

    @app.route('/admin/assign_order/<int:order_id>', methods=['POST'])
    def assign_order(order_id):
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('admin_dashboard'))

        agent_id = request.form.get('agent_id')
        order = db.session.get(Order, order_id)
        if not order:
             flash('Order not found', 'error')
             return redirect(url_for('admin_dashboard'))

        agent = db.session.get(Agent, agent_id)
        if not agent:
             flash('Agent not found', 'error')
             return redirect(url_for('admin_dashboard'))

        # Update order
        order.agent_id = agent_id
        order.status = 'confirmed'
        db.session.commit()
        # Send notification to agent
        agent_email_content = f"""
        <h3>New Order Assigned</h3>
        <p><strong>Order Code:</strong> {order.order_code}</p>
        <p><strong>Customer:</strong> {order.customer.full_name}</p>
        <p><strong>Customer Email:</strong> {order.customer.email}</p>
        <p><strong>Number of Copies (BW):</strong> {order.num_copies_bw}</p>
        <p><strong>Number of Copies (Color):</strong> {order.num_copies_color}</p>
        <p><strong>Status:</strong> Confirmed</p>
        <p>Please log in to manage this order.</p>
        """
        send_email(agent.email, 'New Order Assigned', agent_email_content)
        flash('Order assigned successfully', 'success')
        return redirect(url_for('admin_dashboard'))

    @app.route('/admin/reset_quota/<int:customer_id>', methods=['POST'])
    def reset_quota(customer_id):
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))

        customer = db.session.get(Customer, customer_id)
        if customer:
            customer.bw_quota_used = 0
            customer.color_quota_used = 0
            db.session.commit()
            flash('Quota reset successfully', 'success')
        else:
            flash('Customer not found', 'error')
        return redirect(url_for('admin_customers'))

    @app.route('/admin/modify_quota/<int:customer_id>', methods=['POST'])
    def modify_quota(customer_id):
        if 'user_id' not in session or session['user_type'] != 'admin':
            return redirect(url_for('login'))

        bw_total = request.form.get('bw_quota_total', type=int, default=1000)
        color_total = request.form.get('color_quota_total', type=int, default=100)

        customer = db.session.get(Customer, customer_id)
        if customer:
            customer.bw_quota_total = bw_total
            customer.color_quota_total = color_total
            db.session.commit()
            flash('Quota modified successfully', 'success')
        else:
            flash('Customer not found', 'error')
        return redirect(url_for('admin_customers'))

    @app.route('/admin/add_customer', methods=['GET', 'POST'])
    @login_required
    def admin_add_customer():
        # Ensure only admins can access this route
        # This check might need adjustment based on how you handle admin authentication
        # if not session.get('is_admin'): # Or use a more robust admin check
        #    return redirect(url_for('index'))
        if request.method == 'POST':
            # Get form data
            full_name = request.form['full_name'].strip()
            phone = request.form['phone'].strip()
            email = request.form['email'].strip()
            customer_code = request.form['customer_code'].strip()
            password = request.form['password']
            bw_quota_total = int(request.form.get('bw_quota_total', 1000))
            color_quota_total = int(request.form.get('color_quota_total', 100))
            # Basic validation (you might want more robust validation)
            if not all([full_name, email, customer_code, password]):
                flash('All fields except phone are required.', 'error')
                return render_template('admin/add_customer.html')

            try:
                # Check if email or customer_code already exists using ORM
                existing = Customer.query.filter(or_(Customer.email == email, Customer.customer_code == customer_code)).first()
                if existing:
                    flash(f'A customer with this email ({email}) or customer code ({customer_code}) already exists.', 'error')
                    return render_template('admin/add_customer.html')
                # Hash the password
                hashed_password = hash_password(password)
                # Create new customer object
                new_customer = Customer(
                    full_name=full_name,
                    phone=phone,
                    email=email,
                    customer_code=customer_code,
                    password=hashed_password,
                    bw_quota_total=bw_quota_total,
                    color_quota_total=color_quota_total,
                    bw_quota_used=0, # Initial quota usage is 0
                    color_quota_used=0
                )
                # Add to session and commit
                db.session.add(new_customer)
                db.session.commit()
                # Get the inserted customer ID for logging (it's available after commit)
                new_customer_id = new_customer.customer_id
                flash(f'Customer "{full_name}" added successfully.', 'success')
                log_action(session['user_id'], 'admin', 'customer_added', 'customer', new_customer_id, f"Added customer {full_name} ({email})")
                return redirect(url_for('admin_customers'))  # Redirect to customers list
            except Exception as e:
                db.session.rollback() # Rollback on error
                flash(f'Error adding customer: {str(e)}', 'error')
                log_action(session['user_id'], 'admin', 'customer_addition_failed', 'customer', None, f"Failed to add customer {full_name}: {str(e)}")
                return render_template('admin/add_customer.html')
        # GET request - show the form
        return render_template('admin/add_customer.html')

    @app.route('/admin/add_agent', methods=['GET', 'POST'])
    @login_required
    def admin_add_agent():
        # Ensure only admins can access this route
        # This check might need adjustment based on how you handle admin authentication
        # if not session.get('is_admin'): # Or use a more robust admin check
        #    return redirect(url_for('index'))
        if request.method == 'POST':
            # Get form data
            full_name = request.form['full_name'].strip()
            phone = request.form['phone'].strip()
            email = request.form['email'].strip()
            agent_code = request.form['agent_code'].strip()
            password = request.form['password']
            # Basic validation (you might want more robust validation)
            if not all([full_name, email, agent_code, password]):
                flash('All fields except phone are required.', 'error')
                return render_template('admin/add_agent.html')

            try:
                # Check if email or agent_code already exists using ORM
                existing = Agent.query.filter(or_(Agent.email == email, Agent.agent_code == agent_code)).first()
                if existing:
                    flash(f'An agent with this email ({email}) or agent code ({agent_code}) already exists.', 'error')
                    return render_template('admin/add_agent.html')
                # Hash the password
                hashed_password = hash_password(password)
                # Create new agent object
                new_agent = Agent(
                    full_name=full_name,
                    phone=phone,
                    email=email,
                    agent_code=agent_code,
                    password=hashed_password
                )
                # Add to session and commit
                db.session.add(new_agent)
                db.session.commit()
                # Get the inserted agent ID for logging (it's available after commit)
                new_agent_id = new_agent.agent_id
                flash(f'Agent "{full_name}" added successfully.', 'success')
                log_action(session['user_id'], 'admin', 'agent_added', 'agent', new_agent_id, f"Added agent {full_name} ({email})")
                return redirect(url_for('admin_agents'))  # Redirect to agents list
            except Exception as e:
                db.session.rollback() # Rollback on error
                flash(f'Error adding agent: {str(e)}', 'error')
                log_action(session['user_id'], 'admin', 'agent_addition_failed', 'agent', None, f"Failed to add agent {full_name}: {str(e)}")
                return render_template('admin/add_agent.html')
        # GET request - show the form
        return render_template('admin/add_agent.html')

    # --- End of Routes defined inside create_app ---

    return app # Return the configured app instance

# The main 'if __name__ == ...' block is outside the function
if __name__ == '__main__':
    # Create the app instance using the factory
    app = create_app()
    # Initialize the database (create tables if they don't exist)
    with app.app_context():
        db.create_all()
    # In a real production environment, you wouldn't use app.run()
    app.run(debug=True)
