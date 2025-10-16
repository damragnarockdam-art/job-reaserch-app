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

@app.route('/agent/orders')
def agent_orders():
    if 'user_id' not in session or session['user_type'] != 'agent':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all orders assigned to this agent
    cursor.execute("SELECT o.*, c.full_name as customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.agent_id = %s ORDER BY o.created_at DESC", (session['user_id'],))
    orders = cursor.fetchall()
    
    cursor.close()
    
    return render_template('agent/orders.html', orders=orders)

@app.route('/customer/orders')
def customer_orders():
    if 'user_id' not in session or session['user_type'] != 'customer':
        return redirect(url_for('login'))
    
    cursor = mysql.connection.cursor()
    
    # Get all orders for this customer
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
    
    # Check if order belongs to this agent
    cursor.execute("SELECT order_id FROM orders WHERE order_id = %s AND agent_id = %s", (order_id, session['user_id']))
    order = cursor.fetchone()
    
    if order:
        cursor.execute("UPDATE orders SET status = %s WHERE order_id = %s", (new_status, order_id))
        mysql.connection.commit()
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
    
    # Get available agents
    cursor.execute("SELECT * FROM agents")
    agents = cursor.fetchall()
    
    # Get all customers for quota management
    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()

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
    
    # This would handle CSV import for customers
    # For now, we'll just redirect
    flash('CSV import functionality would be implemented here', 'info')
    return redirect(url_for('admin_customers'))

@app.route('/admin/import_agents', methods=['POST'])
def import_agents():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    # This would handle CSV import for agents
    # For now, we'll just redirect
    flash('CSV import functionality would be implemented here', 'info')
    return redirect(url_for('admin_agents'))

@app.route('/admin/import_orders', methods=['POST'])
def import_orders():
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    # This would handle CSV import for orders
    # For now, we'll just redirect
    flash('CSV import functionality would be implemented here', 'info')
    return redirect(url_for('admin_orders'))

@app.route('/admin/assign_order/<int:order_id>', methods=['POST'])
def assign_order(order_id):
    if 'user_id' not in session or session['user_type'] != 'admin':
        return redirect(url_for('login'))
    
    agent_id = request.form.get('agent_id')
    
    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE orders SET agent_id = %s, status = 'confirmed' WHERE order_id = %s", (agent_id, order_id))
    mysql.connection.commit()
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

if __name__ == '__main__':
    app.run(debug=True)