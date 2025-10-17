from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from config import Config
from database import init_db, create_tables
from utils.auth import hash_password, verify_password, generate_random_code, generate_order_code, generate_customer_code, generate_agent_code
import os
import uuid
import csv  # Add this line
from werkzeug.utils import secure_filename  # Add this line
from captcha.image import ImageCaptcha
import random
import io
from flask import send_file
import base64
from flask_mail import Mail, Message


def generate_captcha():
    captcha_text = str(random.randint(1000, 9999))
    return captcha_text

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'csv'}

app = Flask(__name__)
app.config.from_object(Config)
mail = Mail(app)

def send_email(to, subject, template):
    """Send email notification"""
    try:
        msg = Message(
            subject=subject,
            recipients=[to],
            html=template,
            sender=app.config['MAIL_DEFAULT_SENDER']
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False
    

def log_action(user_id, user_type, action, target_entity=None, target_id=None, details=None):
    """Log user actions for traceability"""
    cursor = mysql.connection.cursor()
    cursor.execute('''
        INSERT INTO logs (user_id, user_type, action, target_entity, target_id, details)
        VALUES (%s, %s, %s, %s, %s, %s)
    ''', (user_id, user_type, action, target_entity, target_id, details))
    mysql.connection.commit()
    cursor.close()

# Initialize database
mysql = init_db(app)

# Create tables on startup
with app.app_context():
    create_tables(mysql)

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
            return render_template('auth/login.html')
        
        cursor = mysql.connection.cursor()
        
        # Check if user exists in customers table
        cursor.execute("SELECT * FROM customers WHERE email = %s", (email,))
        customer = cursor.fetchone()
        
        if customer and verify_password(password, customer['password']):
            session['user_id'] = customer['customer_id']
            session['user_type'] = 'customer'
            session['full_name'] = customer['full_name']
            log_action(customer['customer_id'], 'customer', 'login', 'customer', customer['customer_id'])
            cursor.close()
            return redirect(url_for('customer_dashboard'))
        
        # Check if user exists in agents table
        cursor.execute("SELECT * FROM agents WHERE email = %s", (email,))
        agent = cursor.fetchone()
        
        if agent and verify_password(password, agent['password']):
            session['user_id'] = agent['agent_id']
            session['user_type'] = 'agent'
            session['full_name'] = agent['full_name']
            log_action(agent['agent_id'], 'agent', 'login', 'agent', agent['agent_id'])
            cursor.close()
            return redirect(url_for('agent_dashboard'))
        
        # For admin, we'll use a simple check (in real app, use proper admin table)
        if email == 'admin@example.com' and password == 'admin123':
            session['user_id'] = 1
            session['user_type'] = 'admin'
            session['full_name'] = 'Admin'
            log_action(1, 'admin', 'login', 'admin', 1)
            cursor.close()
            return redirect(url_for('admin_dashboard'))
        
        cursor.close()
        flash('Invalid email or password', 'error')
        log_action(None, 'unknown', 'failed_login', 'user', None, f"Failed login attempt for email: {email}")
    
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
        email = request.form['email']
        
        # In a real app, you would send an email with a reset link
        # For now, just show a message
        flash('Password reset instructions sent to your email', 'success')
        return redirect(url_for('login'))
    
    return render_template('auth/forgot_password.html')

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
    
    cursor = mysql.connection.cursor()
    
    # Get customer info
    cursor.execute("SELECT * FROM customers WHERE customer_id = %s", (session['user_id'],))
    customer = cursor.fetchone()
    
    # Build query for pending orders with search and sort
    pending_query = "SELECT * FROM orders WHERE customer_id = %s AND status IN ('pending', 'confirmed', 'in_progress', 'cancellation_requested')"
    pending_params = [session['user_id']]
    
    # Build query for all orders with search and sort
    all_query = "SELECT * FROM orders WHERE customer_id = %s"
    all_params = [session['user_id']]
    
    # Add search functionality
    if search:
        pending_query += " AND (order_code LIKE %s OR order_name LIKE %s)"
        pending_params.extend([f'%{search}%', f'%{search}%'])
        all_query += " AND (order_code LIKE %s OR order_name LIKE %s)"
        all_params.extend([f'%{search}%', f'%{search}%'])
    
    # Add sorting
    valid_sort_columns = ['created_at', 'num_copies_bw', 'num_copies_color']
    if sort_by in valid_sort_columns:
        pending_query += f" ORDER BY {sort_by} {'DESC' if sort_order == 'desc' else 'ASC'}"
        all_query += f" ORDER BY {sort_by} {'DESC' if sort_order == 'desc' else 'ASC'}"
    else:
        pending_query += " ORDER BY created_at DESC"
        all_query += " ORDER BY created_at DESC"
    
    # Limit for pagination (get 10 per page)
    offset = (page - 1) * 10
    all_query += " LIMIT %s OFFSET %s"
    all_params.extend([10, offset])
    
    # Get pending orders
    cursor.execute(pending_query, pending_params)
    pending_orders = cursor.fetchall()
    
    # Get all orders for pagination
    cursor.execute(all_query, all_params)
    all_orders = cursor.fetchall()
    
    # Get total count for pagination
    count_query = "SELECT COUNT(*) as total FROM orders WHERE customer_id = %s"
    count_params = [session['user_id']]
    if search:
        count_query += " AND (order_code LIKE %s OR order_name LIKE %s)"
        count_params.extend([f'%{search}%', f'%{search}%'])
    
    cursor.execute(count_query, count_params)
    total_orders = cursor.fetchone()['total']
    
    cursor.close()
    
    # Calculate pagination
    total_pages = (total_orders + 9) // 10  # Round up division
    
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
    search = request.args.get('search', '')
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'desc')
    
    cursor = mysql.connection.cursor()
    
    # Build query with search and sort
    query = "SELECT * FROM orders WHERE customer_id = %s"
    params = [session['user_id']]
    
    # Add search functionality
    if search:
        query += " AND (order_code LIKE %s OR order_name LIKE %s)"
        params.extend([f'%{search}%', f'%{search}%'])
    
    # Add sorting
    valid_sort_columns = ['created_at', 'num_copies_bw', 'num_copies_color']
    if sort_by in valid_sort_columns:
        query += f" ORDER BY {sort_by} {'DESC' if sort_order == 'desc' else 'ASC'}"
    else:
        query += " ORDER BY created_at DESC"
    
    # Limit for pagination (get 10 per page)
    offset = (page - 1) * 10
    query += " LIMIT %s OFFSET %s"
    params.extend([10, offset])
    
    # Get orders
    cursor.execute(query, params)
    orders = cursor.fetchall()
    
    # Get total count for pagination
    count_query = "SELECT COUNT(*) as total FROM orders WHERE customer_id = %s"
    count_params = [session['user_id']]
    if search:
        count_query += " AND (order_code LIKE %s OR order_name LIKE %s)"
        count_params.extend([f'%{search}%', f'%{search}%'])
    
    cursor.execute(count_query, count_params)
    total_orders = cursor.fetchone()['total']
    
    cursor.close()
    
    # Calculate pagination
    total_pages = (total_orders + 9) // 10  # Round up division
    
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
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT bw_quota_total, color_quota_total, bw_quota_used, color_quota_used, full_name, email FROM customers WHERE customer_id = %s", (session['user_id'],))
        customer = cursor.fetchone()
        
        # Calculate required quota
        if print_type == 'color':
            required_color = num_copies
            required_bw = 0
        else:
            required_color = 0
            required_bw = num_copies
        
        # Check if quota is sufficient
        if (customer['bw_quota_used'] + required_bw > customer['bw_quota_total'] or 
            customer['color_quota_used'] + required_color > customer['color_quota_total']):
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
        
        # Insert order
        cursor.execute('''
            INSERT INTO orders (order_code, customer_id, file_path, num_copies_bw, num_copies_color, 
                               is_double_sided, orientation, sheet_size, comments, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            order_code, session['user_id'], file_path, 
            required_bw if print_type == 'black' else 0,
            required_color if print_type == 'color' else 0,
            side_type == 'double', orientation, sheet_size, comments, 'pending'
        ))
        
        order_id = cursor.lastrowid
        mysql.connection.commit()
        
        # Update customer quota usage
        cursor.execute('''
            UPDATE customers 
            SET bw_quota_used = bw_quota_used + %s, color_quota_used = color_quota_used + %s 
            WHERE customer_id = %s
        ''', (
            required_bw if print_type == 'black' else 0,
            required_color if print_type == 'color' else 0,
            session['user_id']
        ))
        mysql.connection.commit()
        
        # Send notification to admin
        admin_email_content = f"""
        <h3>New Order Placed</h3>
        <p><strong>Customer:</strong> {customer['full_name']}</p>
        <p><strong>Email:</strong> {customer['email']}</p>
        <p><strong>Order Code:</strong> {order_code}</p>
        <p><strong>Number of Copies (BW):</strong> {required_bw if print_type == 'black' else 0}</p>
        <p><strong>Number of Copies (Color):</strong> {required_color if print_type == 'color' else 0}</p>
        <p><strong>Status:</strong> Pending</p>
        <p>Please log in to assign an agent to this order.</p>
        """
        
        # In a real app, you'd get admin email from database
        send_email('admin@example.com', 'New Order Placed', admin_email_content)
        
        # Check quota and send warning if needed
        check_quota_and_notify(session['user_id'])
        
        cursor.close()
        
        flash('Order placed successfully', 'success')
        log_action(session['user_id'], 'customer', 'order_placed', 'order', order_id, f"Order {order_code} placed by customer")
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
    
    new_name = request.form.get('order_name')
    
    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE orders SET order_name = %s WHERE order_id = %s AND customer_id = %s", 
                   (new_name, order_id, session['user_id']))
    mysql.connection.commit()
    cursor.close()
    
    flash('Order renamed successfully', 'success')
    return redirect(url_for('customer_orders'))

@app.route('/customer/duplicate_order/<int:order_id>')
def duplicate_order(order_id):
    if 'user_id' not in session or session['user_type'] != 'customer':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get the original order
    cursor.execute("SELECT * FROM orders WHERE order_id = %s AND customer_id = %s", (order_id, session['user_id']))
    original_order = cursor.fetchone()
    
    if original_order:
        # Create a new order with same details but new order code
        new_order_code = generate_order_code()
        
        cursor.execute('''
            INSERT INTO orders (order_code, customer_id, file_path, num_copies_bw, num_copies_color, 
                               is_double_sided, orientation, sheet_size, comments, status, order_name)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            new_order_code, session['user_id'], original_order['file_path'],
            original_order['num_copies_bw'], original_order['num_copies_color'],
            original_order['is_double_sided'], original_order['orientation'],
            original_order['sheet_size'], original_order['comments'], 'pending',
            f"Copy of {original_order['order_name'] or original_order['order_code']}"
        ))
        
        mysql.connection.commit()
        flash('Order duplicated successfully', 'success')
    
    cursor.close()
    return redirect(url_for('customer_dashboard'))

@app.route('/customer/cancel_order/<int:order_id>')
def cancel_order(order_id):
    if 'user_id' not in session or session['user_type'] != 'customer':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get order status
    cursor.execute("SELECT status FROM orders WHERE order_id = %s AND customer_id = %s", (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if order:
        if order['status'] == 'confirmed':
            # Change to cancellation requested instead of canceling directly
            cursor.execute("UPDATE orders SET status = 'cancellation_requested' WHERE order_id = %s", (order_id,))
            flash('Cancellation request sent to agent', 'success')
        elif order['status'] in ['pending']:
            # Directly cancel pending orders
            cursor.execute("UPDATE orders SET status = 'canceled' WHERE order_id = %s", (order_id,))
            flash('Order canceled successfully', 'success')
    
    mysql.connection.commit()
    cursor.close()
    return redirect(url_for('customer_dashboard'))

def check_quota_and_notify(customer_id):
    """Check if customer quota is below 20% and send notification"""
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT full_name, email, bw_quota_total, color_quota_total, bw_quota_used, color_quota_used FROM customers WHERE customer_id = %s", (customer_id,))
    customer = cursor.fetchone()
    
    if customer:
        # Check BW quota
        if customer['bw_quota_total'] > 0:
            bw_percent_remaining = ((customer['bw_quota_total'] - customer['bw_quota_used']) / customer['bw_quota_total']) * 100
            if bw_percent_remaining <= 20:
                # Send warning email
                email_content = f"""
                <h3>Quota Warning</h3>
                <p><strong>Customer:</strong> {customer['full_name']}</p>
                <p><strong>Black & White Quota:</strong> {customer['bw_quota_used']}/{customer['bw_quota_total']} used ({bw_percent_remaining:.1f}% remaining)</p>
                <p>Please consider requesting a quota refill.</p>
                """
                send_email(customer['email'], 'Quota Warning - Low BW Quota', email_content)
        
        # Check Color quota
        if customer['color_quota_total'] > 0:
            color_percent_remaining = ((customer['color_quota_total'] - customer['color_quota_used']) / customer['color_quota_total']) * 100
            if color_percent_remaining <= 20:
                # Send warning email
                email_content = f"""
                <h3>Quota Warning</h3>
                <p><strong>Customer:</strong> {customer['full_name']}</p>
                <p><strong>Color Quota:</strong> {customer['color_quota_used']}/{customer['color_quota_total']} used ({color_percent_remaining:.1f}% remaining)</p>
                <p>Please consider requesting a quota refill.</p>
                """
                send_email(customer['email'], 'Quota Warning - Low Color Quota', email_content)
    
    cursor.close()


# Agent routes
@app.route('/agent/dashboard')
def agent_dashboard():
    if 'user_id' not in session or session['user_type'] != 'agent':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get agent info
    cursor.execute("SELECT * FROM agents WHERE agent_id = %s", (session['user_id'],))
    agent = cursor.fetchone()
    
    # Get assigned orders
    cursor.execute("SELECT o.*, c.full_name as customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.agent_id = %s AND o.status IN ('confirmed', 'in_progress') ORDER BY o.created_at DESC LIMIT 5", (session['user_id'],))
    assigned_orders = cursor.fetchall()
    
    # Get completed orders
    cursor.execute("SELECT o.*, c.full_name as customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.agent_id = %s AND o.status = 'completed' ORDER BY o.created_at DESC LIMIT 5", (session['user_id'],))
    completed_orders = cursor.fetchall()
    
    cursor.close()
    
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
    
    cursor = mysql.connection.cursor()
    
    # Build query with search and sort
    query = """SELECT o.*, c.full_name as customer_name FROM orders o 
               JOIN customers c ON o.customer_id = c.customer_id 
               WHERE o.agent_id = %s"""
    params = [session['user_id']]
    
    # Add search functionality
    if search:
        query += " AND (o.order_code LIKE %s OR o.order_name LIKE %s OR c.full_name LIKE %s)"
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
    
    # Add sorting
    valid_sort_columns = ['o.created_at', 'o.num_copies_bw', 'o.num_copies_color']
    if sort_by in valid_sort_columns:
        query += f" ORDER BY {sort_by} {'DESC' if sort_order == 'desc' else 'ASC'}"
    else:
        query += " ORDER BY o.created_at DESC"
    
    # Limit for pagination (get 10 per page)
    offset = (page - 1) * 10
    query += " LIMIT %s OFFSET %s"
    params.extend([10, offset])
    
    # Get orders
    cursor.execute(query, params)
    orders = cursor.fetchall()
    
    # Get total count for pagination
    count_query = """SELECT COUNT(*) as total FROM orders o 
                     JOIN customers c ON o.customer_id = c.customer_id 
                     WHERE o.agent_id = %s"""
    count_params = [session['user_id']]
    if search:
        count_query += " AND (o.order_code LIKE %s OR o.order_name LIKE %s OR c.full_name LIKE %s)"
        count_params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
    
    cursor.execute(count_query, count_params)
    total_orders = cursor.fetchone()['total']
    
    cursor.close()
    
    # Calculate pagination
    total_pages = (total_orders + 9) // 10  # Round up division
    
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
    
    cursor = mysql.connection.cursor()
    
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
        cursor.execute("SELECT bw_quota_total, color_quota_total, bw_quota_used, color_quota_used FROM customers WHERE customer_id = %s", (customer_id,))
        customer = cursor.fetchone()
        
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
        if (customer['bw_quota_used'] + required_bw > customer['bw_quota_total'] or 
            customer['color_quota_used'] + required_color > customer['color_quota_total']):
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
        
        # Insert order for the selected customer
        cursor.execute('''
            INSERT INTO orders (order_code, customer_id, file_path, num_copies_bw, num_copies_color, 
                               is_double_sided, orientation, sheet_size, comments, status, agent_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            order_code, customer_id, file_path, 
            required_bw if print_type == 'black' else 0,
            required_color if print_type == 'color' else 0,
            side_type == 'double', orientation, sheet_size, comments, 'pending', session['user_id']
        ))
        
        mysql.connection.commit()
        cursor.close()
        
        flash('Order placed successfully for customer', 'success')
        return redirect(url_for('agent_dashboard'))
    
    # Get all customers for the dropdown
    cursor.execute("SELECT customer_id, full_name, email FROM customers ORDER BY full_name")
    customers = cursor.fetchall()
    cursor.close()
    
    return render_template('agent/place_order_for_customer.html', customers=customers)

@app.route('/agent/update_order_status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if 'user_id' not in session or session['user_type'] != 'agent':
        return redirect(url_for('login'))
    
    new_status = request.form.get('status')
    
    # Validate that the order belongs to this agent and status is valid
    valid_statuses = ['confirmed', 'in_progress', 'completed']
    if new_status not in valid_statuses:
        flash('Invalid status', 'error')
        return redirect(url_for('agent_dashboard'))
    
    cursor = mysql.connection.cursor()
    
    # Check if order belongs to this agent and get details
    cursor.execute("""
        SELECT o.*, c.full_name as customer_name, c.email as customer_email 
        FROM orders o 
        JOIN customers c ON o.customer_id = c.customer_id 
        WHERE o.order_id = %s AND o.agent_id = %s
    """, (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if order:
        cursor.execute("UPDATE orders SET status = %s WHERE order_id = %s", (new_status, order_id))
        mysql.connection.commit()
        
        # Send notification to customer
        customer_email_content = f"""
        <h3>Order Status Updated</h3>
        <p><strong>Order Code:</strong> {order['order_code']}</p>
        <p><strong>New Status:</strong> {new_status.title()}</p>
        <p><strong>Previous Status:</strong> {order['status'].title()}</p>
        <p>Your order status has been updated by the agent.</p>
        """
        
        send_email(order['customer_email'], f'Order {order["order_code"]} Status Updated', customer_email_content)
        
        flash('Order status updated successfully', 'success')
    else:
        flash('Unauthorized access to this order', 'error')
    
    cursor.close()
    return redirect(url_for('agent_dashboard'))

@app.route('/agent/cancel_order/<int:order_id>')
def agent_cancel_order(order_id):
    if 'user_id' not in session or session['user_type'] != 'agent':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Check if order belongs to this agent and is confirmed
    cursor.execute("SELECT status FROM orders WHERE order_id = %s AND agent_id = %s", (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if order and order['status'] == 'confirmed':
        cursor.execute("UPDATE orders SET status = 'canceled' WHERE order_id = %s", (order_id,))
        mysql.connection.commit()
        flash('Order canceled successfully', 'success')
    else:
        flash('Cannot cancel this order', 'error')
    
    cursor.close()
    return redirect(url_for('agent_dashboard'))

# Admin routes
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get metrics
    cursor.execute("SELECT COUNT(*) as total_orders FROM orders WHERE MONTH(created_at) = MONTH(CURDATE()) AND YEAR(created_at) = YEAR(CURDATE())")
    total_orders = cursor.fetchone()['total_orders']
    
    cursor.execute("SELECT COUNT(*) as canceled_orders FROM orders WHERE status = 'canceled' AND MONTH(created_at) = MONTH(CURDATE()) AND YEAR(created_at) = YEAR(CURDATE())")
    canceled_orders = cursor.fetchone()['canceled_orders']
    
    cursor.execute("SELECT COUNT(*) as completed_orders FROM orders WHERE status = 'completed' AND MONTH(created_at) = MONTH(CURDATE()) AND YEAR(created_at) = YEAR(CURDATE())")
    completed_orders = cursor.fetchone()['completed_orders']
    
    # Get new orders
    cursor.execute("SELECT o.*, c.full_name as customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.status = 'pending' ORDER BY o.created_at ASC")
    new_orders = cursor.fetchall()
    
    # Get available agents with their order counts and prioritize based on logic
    cursor.execute("SELECT * FROM agents")
    agents = cursor.fetchall()
    
    # Calculate order counts for each agent
    for agent in agents:
        # Count all orders assigned to this agent
        cursor.execute("SELECT COUNT(*) as total_orders FROM orders WHERE agent_id = %s", (agent['agent_id'],))
        agent['total_orders'] = cursor.fetchone()['total_orders']
        
        # Count orders in 'in_progress' status
        cursor.execute("SELECT COUNT(*) as in_progress_orders FROM orders WHERE agent_id = %s AND status = 'in_progress'", (agent['agent_id'],))
        agent['in_progress_orders'] = cursor.fetchone()['in_progress_orders']
        
        # Count orders in 'confirmed' status
        cursor.execute("SELECT COUNT(*) as confirmed_orders FROM orders WHERE agent_id = %s AND status = 'confirmed'", (agent['agent_id'],))
        agent['confirmed_orders'] = cursor.fetchone()['confirmed_orders']
    
    # Sort agents based on priority logic:
    # 1. Agents with fewer than 50 active orders (total < 50)
    # 2. Among those, prioritize by fewer 'in_progress' orders first
    # 3. Then by fewer 'confirmed' orders
    agents.sort(key=lambda x: (
        1 if x['total_orders'] >= 50 else 0,  # Prioritize agents with < 50 orders
        x['in_progress_orders'],  # Then by in_progress orders (fewer first)
        x['confirmed_orders']     # Then by confirmed orders (fewer first)
    ))
    
    # Get all customers for quota management
    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()

    cursor.close()
    
    return render_template('admin/dashboard.html', total_orders=total_orders, 
                          canceled_orders=canceled_orders, completed_orders=completed_orders,
                          new_orders=new_orders, agents=agents, customers=customers)

@app.route('/admin/orders')
def admin_orders():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all orders
    cursor.execute("SELECT o.*, c.full_name as customer_name, a.full_name as agent_name FROM orders o LEFT JOIN customers c ON o.customer_id = c.customer_id LEFT JOIN agents a ON o.agent_id = a.agent_id ORDER BY o.created_at DESC")
    orders = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/agents')
def admin_agents():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all agents
    cursor.execute("SELECT * FROM agents ORDER BY created_at DESC")
    agents = cursor.fetchall()
    
    # For each agent, get their orders
    for agent in agents:
        cursor.execute("SELECT * FROM orders WHERE agent_id = %s ORDER BY created_at DESC", (agent['agent_id'],))
        agent['orders'] = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin/agents.html', agents=agents)

@app.route('/admin/customers')
def admin_customers():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all customers
    cursor.execute("SELECT * FROM customers ORDER BY created_at DESC")
    customers = cursor.fetchall()
    
    # Get all orders to display in customer modals
    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC")
    orders = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin/customers.html', customers=customers, orders=orders)

@app.route('/admin/import_customers', methods=['POST'])
def import_customers():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('admin_customers'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('admin_customers'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp', filename)
        
        # Create temp directory if it doesn't exist
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        file.save(filepath)
        
        # Read and process CSV
        with open(filepath, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            cursor = mysql.connection.cursor()
            
            for row in reader:
                cursor.execute('''
                    INSERT INTO customers (full_name, customer_code, phone, email, password, bw_quota_total, color_quota_total, bw_quota_used, color_quota_used)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    row['full_name'],
                    row['customer_code'],
                    row['phone'],
                    row['email'],
                    hash_password(row['password']),  # Hash the password
                    int(row['bw_quota_total']),
                    int(row['color_quota_total']),
                    int(row.get('bw_quota_used', 0)),
                    int(row.get('color_quota_used', 0))
                ))
            
            mysql.connection.commit()
            cursor.close()
        
        os.remove(filepath)  # Clean up temp file
        flash('Customers imported successfully', 'success')
    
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
        with open(filepath, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            cursor = mysql.connection.cursor()
            
            for row in reader:
                cursor.execute('''
                    INSERT INTO agents (full_name, agent_code, phone, email, password)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (
                    row['full_name'],
                    row['agent_code'],
                    row['phone'],
                    row['email'],
                    hash_password(row['password'])  # Hash the password
                ))
            
            mysql.connection.commit()
            cursor.close()
        
        os.remove(filepath)  # Clean up temp file
        flash('Agents imported successfully', 'success')
    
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
        with open(filepath, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            cursor = mysql.connection.cursor()
            
            for row in reader:
                # Get agent_id and customer_id from codes
                cursor.execute("SELECT agent_id FROM agents WHERE agent_code = %s", (row['agent_code'],))
                agent_result = cursor.fetchone()
                agent_id = agent_result['agent_id'] if agent_result else None
                
                cursor.execute("SELECT customer_id FROM customers WHERE customer_code = %s", (row['customer_code'],))
                customer_result = cursor.fetchone()
                customer_id = customer_result['customer_id'] if customer_result else None
                
                if agent_id and customer_id:
                    order_details = row['order_details']
                    cursor.execute('''
                        INSERT INTO orders (order_code, customer_id, agent_id, num_copies_bw, num_copies_color, 
                                           is_double_sided, orientation, sheet_size, comments, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ''', (
                        row['order_code'],
                        customer_id,
                        agent_id,
                        0,  # Default num_copies_bw
                        0,  # Default num_copies_color
                        False,  # Default is_double_sided
                        'portrait',  # Default orientation
                        'A4',  # Default sheet_size
                        'Imported order',  # Default comments
                        'pending'  # Default status
                    ))
            
            mysql.connection.commit()
            cursor.close()
        
        os.remove(filepath)  # Clean up temp file
        flash('Orders imported successfully', 'success')
    
    return redirect(url_for('admin_orders'))

@app.route('/admin/assign_order/<int:order_id>', methods=['POST'])
def assign_order(order_id):
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    agent_id = request.form.get('agent_id')
    
    cursor = mysql.connection.cursor()
    
    # Get order details
    cursor.execute("SELECT o.*, c.full_name as customer_name, c.email as customer_email FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.order_id = %s", (order_id,))
    order = cursor.fetchone()
    
    # Get agent details
    cursor.execute("SELECT full_name, email FROM agents WHERE agent_id = %s", (agent_id,))
    agent = cursor.fetchone()
    
    # Update order
    cursor.execute("UPDATE orders SET agent_id = %s, status = 'confirmed' WHERE order_id = %s", (agent_id, order_id))
    mysql.connection.commit()
    
    # Send notification to agent
    agent_email_content = f"""
    <h3>New Order Assigned</h3>
    <p><strong>Order Code:</strong> {order['order_code']}</p>
    <p><strong>Customer:</strong> {order['customer_name']}</p>
    <p><strong>Customer Email:</strong> {order['customer_email']}</p>
    <p><strong>Number of Copies (BW):</strong> {order['num_copies_bw']}</p>
    <p><strong>Number of Copies (Color):</strong> {order['num_copies_color']}</p>
    <p><strong>Status:</strong> Confirmed</p>
    <p>Please log in to manage this order.</p>
    """
    
    send_email(agent['email'], 'New Order Assigned', agent_email_content)
    
    cursor.close()
    
    flash('Order assigned successfully', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reset_quota/<int:customer_id>', methods=['POST'])
def reset_quota(customer_id):
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT bw_quota_total, color_quota_total FROM customers WHERE customer_id = %s", (customer_id,))
    customer = cursor.fetchone()
    
    cursor.execute("UPDATE customers SET bw_quota_used = 0, color_quota_used = 0 WHERE customer_id = %s", (customer_id,))
    mysql.connection.commit()
    cursor.close()
    
    flash('Quota reset successfully', 'success')
    return redirect(url_for('admin_customers'))

@app.route('/admin/modify_quota/<int:customer_id>', methods=['POST'])
def modify_quota(customer_id):
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    bw_total = request.form.get('bw_quota_total', type=int, default=1000)
    color_total = request.form.get('color_quota_total', type=int, default=100)
    
    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE customers SET bw_quota_total = %s, color_quota_total = %s WHERE customer_id = %s", 
                   (bw_total, color_total, customer_id))
    mysql.connection.commit()
    cursor.close()
    
    flash('Quota modified successfully', 'success')
    return redirect(url_for('admin_customers'))

if __name__ == '__main__':
    app.run(debug=True)