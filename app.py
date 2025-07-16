from flask import Flask, render_template, request, redirect, url_for, flash, abort, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import os
import uuid
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import requests
import base64
import json
import qrcode

# Initialize Flask App
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///product_listing.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Image upload configuration
UPLOAD_FOLDER = 'static/product_images'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize Extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Database Models
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password = db.Column(db.String(200), nullable=False)
    user_type = db.Column(db.String(20), nullable=False)  # 'vendor' or 'customer'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with products
    products = db.relationship('Product', backref='vendor', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(100), nullable=False)
    product_description = db.Column(db.String(200), nullable=True)  # Max 10 words approx
    product_quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)
    manufacture_date = db.Column(db.Date, nullable=False)
    expiry_date = db.Column(db.Date, nullable=False)
    product_image = db.Column(db.String(200), nullable=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    qr_code = db.Column(db.String(200), nullable=True)  # Path to QR code image

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, confirmed, delivered, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = db.relationship('User', backref='orders')
    order_items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price_per_unit = db.Column(db.Float, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    
    # Relationships
    product = db.relationship('Product', backref='order_items')

class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    customer = db.relationship('User', backref='cart_items')
    product = db.relationship('Product', backref='cart_items')
    
    # Ensure unique product per customer in cart
    __table_args__ = (db.UniqueConstraint('customer_id', 'product_id', name='unique_customer_product'),)
# User loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper Functions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_upload_folder():
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

def generate_qr_code(product_id):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(f"http://127.0.0.1:8080/product/{product_id}")
    qr.make(fit=True)
    qr_code_path = os.path.join('static/qr_codes', f"{product_id}.png")
    os.makedirs(os.path.dirname(qr_code_path), exist_ok=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(qr_code_path)
    return qr_code_path

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        user_type = request.form['user_type']
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(username=username).first():
            flash('Username already taken!', 'danger')
            return redirect(url_for('register'))
        
        # Create new user
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(
            username=username,
            email=email,
            phone=phone,
            password=hashed_password,
            user_type=user_type
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user_type = request.form['user_type']
        
        user = User.query.filter_by(email=email, user_type=user_type).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            
            if user_type == 'vendor':
                return redirect(url_for('vendor_dashboard'))
            elif user_type == 'customer':
                return redirect(url_for('customer_dashboard'))
        else:
            flash('Invalid credentials or user type!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully!', 'success')
    return redirect(url_for('home'))

@app.route('/vendor')
@login_required
def vendor_dashboard():
    if current_user.user_type != 'vendor':
        abort(403)
    
    # Get vendor's products
    products = Product.query.filter_by(vendor_id=current_user.id).order_by(Product.created_at.desc()).all()
    
    # Get some basic statistics
    total_products = len(products)
    total_quantity = sum(product.product_quantity for product in products)
    expiring_soon = len([p for p in products if p.expiry_date <= date.today() + timedelta(days=30)])
    
    return render_template(
        'vendor.html', 
        products=products,
        total_products=total_products,
        total_quantity=total_quantity,
        expiring_soon=expiring_soon,
        date=date,
        timedelta=timedelta
    )

@app.route('/add_product', methods=['POST'])
@login_required
def add_product():
    if current_user.user_type != 'vendor':
        abort(403)
    
    create_upload_folder()
    
    product_name = request.form['product_name']
    product_description = request.form['product_description']
    product_quantity = int(request.form['product_quantity'])
    price = float(request.form['price'])
    manufacture_date = datetime.strptime(request.form['manufacture_date'], '%Y-%m-%d').date()
    expiry_date = datetime.strptime(request.form['expiry_date'], '%Y-%m-%d').date()
    
    # Validate dates
    if manufacture_date >= expiry_date:
        flash('Manufacture date must be before expiry date!', 'danger')
        return redirect(url_for('vendor_dashboard'))
    
    # Handle image upload
    image_filename = None
    if 'product_image' in request.files:
        file = request.files['product_image']
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Add timestamp to filename to avoid conflicts
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
            filename = timestamp + filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_filename = filename
    
    # Create new product (without QR code yet)
    new_product = Product(
        product_name=product_name,
        product_description=product_description,
        product_quantity=product_quantity,
        price=price,
        manufacture_date=manufacture_date,
        expiry_date=expiry_date,
        product_image=image_filename,
        vendor_id=current_user.id
    )
    
    db.session.add(new_product)
    db.session.commit()
    
    # Generate QR code after product has an ID
    qr_code_path = generate_qr_code(new_product.id)
    new_product.qr_code = os.path.relpath(qr_code_path, 'static')  # Store relative path
    db.session.commit()
    
    flash('Product added successfully!', 'success')
    return redirect(url_for('vendor_dashboard'))

@app.route('/edit_product/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    if current_user.user_type != 'vendor':
        abort(403)
    
    product = Product.query.get_or_404(product_id)
    
    # Check if product belongs to current vendor
    if product.vendor_id != current_user.id:
        abort(403)
    
    if request.method == 'POST':
        product.product_name = request.form['product_name']
        product.product_description = request.form['product_description']
        product.product_quantity = int(request.form['product_quantity'])
        product.price = float(request.form['price'])
        product.manufacture_date = datetime.strptime(request.form['manufacture_date'], '%Y-%m-%d').date()
        product.expiry_date = datetime.strptime(request.form['expiry_date'], '%Y-%m-%d').date()
        
        # Validate dates
        if product.manufacture_date >= product.expiry_date:
            flash('Manufacture date must be before expiry date!', 'danger')
            return redirect(url_for('edit_product', product_id=product_id))
        
        # Handle image update
        if 'product_image' in request.files:
            file = request.files['product_image']
            if file and file.filename != '' and allowed_file(file.filename):
                # Delete old image if exists
                if product.product_image:
                    old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.product_image)
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                
                # Save new image
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
                filename = timestamp + filename
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                product.product_image = filename
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Product updated successfully!', 'success')
        return redirect(url_for('vendor_dashboard'))
    
    return render_template('edit_product.html', product=product)

@app.route('/delete_product/<int:product_id>')
@login_required
def delete_product(product_id):
    if current_user.user_type != 'vendor':
        abort(403)
    
    product = Product.query.get_or_404(product_id)
    
    # Check if product belongs to current vendor
    if product.vendor_id != current_user.id:
        abort(403)
    
    # Delete image file if exists
    if product.product_image:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], product.product_image)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    # Delete QR code file if exists
    if product.qr_code:
        qr_code_path = os.path.join('static', product.qr_code)
        if os.path.exists(qr_code_path):
            os.remove(qr_code_path)
    
    db.session.delete(product)
    db.session.commit()
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('vendor_dashboard'))

@app.route('/customer')
@login_required
def customer_dashboard():
    if current_user.user_type != 'customer':
        abort(403)
    
    from datetime import timedelta
    
    # Get search and filter parameters
    search_query = request.args.get('search', '')
    vendor_filter = request.args.get('vendor', '')
    date_filter = request.args.get('date_filter', '')
    
    # Base query
    query = Product.query.join(User)
    
    # Apply search filter
    if search_query:
        query = query.filter(Product.product_name.contains(search_query))
    
    # Apply vendor filter
    if vendor_filter:
        query = query.filter(User.username.contains(vendor_filter))
    
    # Apply date filter
    if date_filter == 'expiring_soon':
        query = query.filter(Product.expiry_date <= date.today() + timedelta(days=30))
    elif date_filter == 'fresh':
        query = query.filter(Product.manufacture_date >= date.today() - timedelta(days=7))
    
    # Get products
    products = query.order_by(Product.created_at.desc()).all()
    
    # Get all vendors for filter dropdown
    vendors = User.query.filter_by(user_type='vendor').all()
    
    return render_template('customer.html', 
                         products=products, 
                         vendors=vendors,
                         search_query=search_query,
                         vendor_filter=vendor_filter,
                         date_filter=date_filter,
                         date=date,
                         timedelta=timedelta)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    
    # Check if product has enough stock
    if quantity > product.product_quantity:
        flash(f'Only {product.product_quantity} items available in stock!', 'danger')
        return redirect(url_for('customer_dashboard'))
    
    # Check if item already in cart
    existing_cart_item = Cart.query.filter_by(
        customer_id=current_user.id,
        product_id=product_id
    ).first()
    
    if existing_cart_item:
        # Update quantity if total doesn't exceed stock
        new_quantity = existing_cart_item.quantity + quantity
        if new_quantity > product.product_quantity:
            flash(f'Cannot add more items. Only {product.product_quantity} available in stock!', 'danger')
            return redirect(url_for('customer_dashboard'))
        existing_cart_item.quantity = new_quantity
    else:
        # Add new item to cart
        cart_item = Cart(
            customer_id=current_user.id,
            product_id=product_id,
            quantity=quantity
        )
        db.session.add(cart_item)
    
    db.session.commit()
    flash(f'{quantity} x {product.product_name} added to cart!', 'success')
    return redirect(url_for('customer_dashboard'))

@app.route('/cart')
@login_required
def view_cart():
    if current_user.user_type != 'customer':
        abort(403)
    
    cart_items = Cart.query.filter_by(customer_id=current_user.id).all()
    total_amount = sum(item.quantity * item.product.price for item in cart_items)
    
    return render_template('cart.html', cart_items=cart_items, total_amount=total_amount)

@app.route('/update_cart/<int:cart_id>', methods=['POST'])
@login_required
def update_cart(cart_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    cart_item = Cart.query.get_or_404(cart_id)
    
    # Check if cart item belongs to current user
    if cart_item.customer_id != current_user.id:
        abort(403)
    
    new_quantity = int(request.form['quantity'])
    
    if new_quantity <= 0:
        db.session.delete(cart_item)
        flash('Item removed from cart!', 'success')
    elif new_quantity > cart_item.product.product_quantity:
        flash(f'Only {cart_item.product.product_quantity} items available in stock!', 'danger')
        return redirect(url_for('view_cart'))
    else:
        cart_item.quantity = new_quantity
        flash('Cart updated!', 'success')
    
    db.session.commit()
    return redirect(url_for('view_cart'))

@app.route('/remove_from_cart/<int:cart_id>')
@login_required
def remove_from_cart(cart_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    cart_item = Cart.query.get_or_404(cart_id)
    
    # Check if cart item belongs to current user
    if cart_item.customer_id != current_user.id:
        abort(403)
    
    product_name = cart_item.product.product_name
    db.session.delete(cart_item)
    db.session.commit()
    
    flash(f'{product_name} removed from cart!', 'success')
    return redirect(url_for('view_cart'))

@app.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    if current_user.user_type != 'customer':
        abort(403)
    
    cart_items = Cart.query.filter_by(customer_id=current_user.id).all()
    
    if not cart_items:
        flash('Your cart is empty!', 'danger')
        return redirect(url_for('view_cart'))
    
    if request.method == 'POST':
        # Generate order number
        order_number = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{current_user.id}"
        
        # Calculate total amount
        total_amount = sum(item.quantity * item.product.price for item in cart_items)
        
        # Create order
        order = Order(
            order_number=order_number,
            customer_id=current_user.id,
            total_amount=total_amount,
            status='pending'
        )
        db.session.add(order)
        db.session.flush()  # Get the order ID
        
        # Create order items and update product quantities
        for cart_item in cart_items:
            # Check stock availability again
            if cart_item.quantity > cart_item.product.product_quantity:
                db.session.rollback()
                flash(f'Insufficient stock for {cart_item.product.product_name}!', 'danger')
                return redirect(url_for('view_cart'))
            
            # Create order item
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_id,
                quantity=cart_item.quantity,
                price_per_unit=cart_item.product.price,
                total_price=cart_item.quantity * cart_item.product.price
            )
            db.session.add(order_item)
            
            # Update product quantity
            cart_item.product.product_quantity -= cart_item.quantity
        
        # Clear cart
        Cart.query.filter_by(customer_id=current_user.id).delete()
        
        db.session.commit()
        
        flash(f'Order {order_number} placed successfully!', 'success')
        return redirect(url_for('order_confirmation', order_id=order.id))
    
    total_amount = sum(item.quantity * item.product.price for item in cart_items)
    return render_template('checkout.html', cart_items=cart_items, total_amount=total_amount)

@app.route('/order_confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    # Check if order belongs to current user
    if order.customer_id != current_user.id:
        abort(403)
    
    return render_template('order_confirmation.html', order=order)

@app.route('/my_orders')
@login_required
def my_orders():
    if current_user.user_type != 'customer':
        abort(403)
    
    orders = Order.query.filter_by(customer_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('my_orders.html', orders=orders)

@app.route('/vendor_orders')
@login_required
def vendor_orders():
    if current_user.user_type != 'vendor':
        abort(403)
    
    # Get orders for vendor's products
    orders = db.session.query(Order).join(OrderItem).join(Product).filter(
        Product.vendor_id == current_user.id
    ).distinct().order_by(Order.created_at.desc()).all()
    
    return render_template('vendor_orders.html', orders=orders)

@app.route('/update_order_status/<int:order_id>', methods=['POST'])
@login_required
def update_order_status(order_id):
    if current_user.user_type != 'vendor':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    new_status = request.form['status']
    
    # Check if vendor has products in this order
    vendor_has_products = any(
        item.product.vendor_id == current_user.id 
        for item in order.order_items
    )
    
    if not vendor_has_products:
        abort(403)
    
    order.status = new_status
    order.updated_at = datetime.utcnow()
    db.session.commit()
    
    flash(f'Order {order.order_number} status updated to {new_status}!', 'success')
    return redirect(url_for('vendor_orders'))

@app.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    can_order = False
    if current_user.is_authenticated and current_user.user_type == 'customer':
        can_order = True
    if request.method == 'POST' and can_order:
        quantity = int(request.form.get('quantity', 1))
        if quantity > product.product_quantity:
            flash(f'Only {product.product_quantity} items available in stock!', 'danger')
        else:
            # Add to cart logic (reuse from add_to_cart)
            existing_cart_item = Cart.query.filter_by(
                customer_id=current_user.id,
                product_id=product_id
            ).first()
            if existing_cart_item:
                new_quantity = existing_cart_item.quantity + quantity
                if new_quantity > product.product_quantity:
                    flash(f'Cannot add more items. Only {product.product_quantity} available in stock!', 'danger')
                    return redirect(url_for('product_detail', product_id=product_id))
                existing_cart_item.quantity = new_quantity
            else:
                cart_item = Cart(
                    customer_id=current_user.id,
                    product_id=product_id,
                    quantity=quantity
                )
                db.session.add(cart_item)
            db.session.commit()
            flash(f'{quantity} x {product.product_name} added to cart!', 'success')
            return redirect(url_for('product_detail', product_id=product_id))
    return render_template('product_detail.html', product=product, can_order=can_order)

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@app.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    current_user.username = request.form['username']
    current_user.email = request.form['email']
    current_user.phone = request.form['phone']
    
    # Check if username or email already exists (excluding current user)
    existing_user = User.query.filter(
        (User.username == current_user.username) | (User.email == current_user.email),
        User.id != current_user.id
    ).first()
    
    if existing_user:
        flash('Username or email already exists!', 'danger')
        return redirect(url_for('profile'))
    
    db.session.commit()
    flash('Profile updated successfully!', 'success')
    return redirect(url_for('profile'))

@app.route('/generate_description', methods=['POST'])
def generate_description():
    if 'product_image' not in request.files:
        return jsonify({'error': 'No image uploaded.'}), 400
    image = request.files['product_image']
    if image.filename == '':
        return jsonify({'error': 'No image selected.'}), 400
    if not allowed_file(image.filename):
        return jsonify({'error': 'Invalid file type.'}), 400
    try:
        image_b64 = base64.b64encode(image.read()).decode()
        invoke_url = "https://integrate.api.nvidia.com/v1/chat/completions"
        stream = False  # For simplicity, use non-streaming
        headers = {
            "Authorization": "Bearer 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",
            "Accept": "application/json"
        }
        prompt = (
            "You are an assistant for an e-commerce vendor. "
            "Given the following product image, generate a concise, appealing product name and product description suitable for a product listing. "
            "Focus on what the product is, its main features, and its likely use. "
            "Return your response as a JSON object with two fields: 'product_name' and 'description'. "
            "Do not mention that you are an AI or that you are looking at an image.\n"
            f"<img src=\"data:image/png;base64,{image_b64}\" />"
        )
        payload = {
            "model": "meta/llama-4-scout-17b-16e-instruct",
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 180,
            "temperature": 0.8,
            "top_p": 1.0,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0,
            "stream": False
        }
        response = requests.post(invoke_url, headers=headers, json=payload, timeout=60)
        if response.status_code != 200:
            return jsonify({'error': 'Failed to contact VLM API.'}), 500
        data = response.json()
        content = data.get('choices', [{}])[0].get('message', {}).get('content', '').strip()
        # Try to parse JSON from the response
        import re
        import json as pyjson
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if match:
            try:
                result = pyjson.loads(match.group(0))
                product_name = result.get('product_name', '').strip()
                description = result.get('description', '').strip()
                if not description:
                    return jsonify({'error': 'No description generated.'}), 500
                return jsonify({'description': description, 'product_name': product_name})
            except Exception:
                pass  # fallback to below
        # fallback: treat all as description
        return jsonify({'description': content, 'product_name': ''})
    except Exception as e:
        return jsonify({'error': f'Error generating description: {str(e)}'}), 500

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create upload folder if it doesn't exist
        create_upload_folder()
    app.run(host='0.0.0.0', port=8080, debug=True)