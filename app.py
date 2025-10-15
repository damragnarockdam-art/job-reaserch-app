from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from config import Config
from database import init_db, create_tables
from utils.auth import hash_password, verify_password, generate_random_code, generate_order_code, generate_customer_code, generate_agent_code
import os
import uuid

app = Flask(__name__)
app.config.from_object(Config)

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
        
        cursor = mysql.connection.cursor()
        
        # Check if user exists in customers table
        cursor.execute("SELECT * FROM customers WHERE email = %s", (email,))
        customer = cursor.fetchone()
        
        if customer and verify_password(password, customer['password']):
            session['user_id'] = customer['customer_id']
            session['user_type'] = 'customer'
            session['full_name'] = customer['full_name']
            cursor.close()
            return redirect(url_for('customer_dashboard'))
        
        # Check if user exists in agents table
        cursor.execute("SELECT * FROM agents WHERE email = %s", (email,))
        agent = cursor.fetchone()
        
        if agent and verify_password(password, agent['password']):
            session['user_id'] = agent['agent_id']
            session['user_type'] = 'agent'
            session['full_name'] = agent['full_name']
            cursor.close()
            return redirect(url_for('agent_dashboard'))
        
        # For admin, we'll use a simple check (in real app, use proper admin table)
        if email == 'admin@example.com' and password == 'admin123':
            session['user_id'] = 1
            session['user_type'] = 'admin'
            session['full_name'] = 'Admin'
            cursor.close()
            return redirect(url_for('admin_dashboard'))
        
        cursor.close()
        flash('Invalid email or password', 'error')
    
    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# Customer routes
@app.route('/customer/dashboard')
def customer_dashboard():
    if 'user_id' not in session or session['user_type'] != 'customer':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get customer info
    cursor.execute("SELECT * FROM customers WHERE customer_id = %s", (session['user_id'],))
    customer = cursor.fetchone()
    
    # Get pending orders
    cursor.execute("SELECT * FROM orders WHERE customer_id = %s AND status IN ('pending', 'confirmed', 'in_progress', 'cancellation_requested') ORDER BY created_at DESC LIMIT 5", (session['user_id'],))
    pending_orders = cursor.fetchall()
    
    # Get all orders
    cursor.execute("SELECT * FROM orders WHERE customer_id = %s ORDER BY created_at DESC LIMIT 10", (session['user_id'],))
    all_orders = cursor.fetchall()
    
    cursor.close()
    
    return render_template('customer/dashboard.html', customer=customer, pending_orders=pending_orders, all_orders=all_orders)

@app.route('/customer/orders')
def customer_orders():
    if 'user_id' not in session or session['user_type'] != 'customer':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all orders
    cursor.execute("SELECT * FROM orders WHERE customer_id = %s ORDER BY created_at DESC", (session['user_id'],))
    orders = cursor.fetchall()
    
    cursor.close()
    
    return render_template('customer/orders.html', orders=orders)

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
        cursor.execute("SELECT bw_quota_total, color_quota_total, bw_quota_used, color_quota_used FROM customers WHERE customer_id = %s", (session['user_id'],))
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
            return redirect(url_for('place_order'))
        
        # Save file if uploaded
        file_path = None
        if file and file.filename != '':
            filename = f"{uuid.uuid4()}_{file.filename}"
            file_path = f"static/uploads/orders/{filename}"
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
        
        mysql.connection.commit()
        cursor.close()
        
        flash('Order placed successfully', 'success')
        return redirect(url_for('customer_dashboard'))
    
    return render_template('customer/place_order.html')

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
    
    # Get available agents
    cursor.execute("SELECT * FROM agents")
    agents = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin/dashboard.html', total_orders=total_orders, 
                          canceled_orders=canceled_orders, completed_orders=completed_orders,
                          new_orders=new_orders, agents=agents)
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
    
    cursor.close()
    
    return render_template('admin/customers.html', customers=customers)

if __name__ == '__main__':
    app.run(debug=True)