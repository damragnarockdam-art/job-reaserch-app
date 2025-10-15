from werkzeug.security import check_password_hash, generate_password_hash
import random
import string

def hash_password(password):
    return generate_password_hash(password)

def verify_password(password, hashed):
    return check_password_hash(hashed, password)

def generate_random_code(length):
    """Generate random alphanumeric code"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def generate_order_code():
    """Generate unique 4-digit order code"""
    return ''.join(random.choices(string.digits, k=4))

def generate_customer_code():
    """Generate unique 5-digit customer code"""
    return ''.join(random.choices(string.digits, k=5))

def generate_agent_code():
    """Generate unique 6-digit agent code"""
    return ''.join(random.choices(string.digits, k=6))