# Product Listing System

A comprehensive web application for managing product listings with separate interfaces for vendors and customers.

## 🚀 Features

### For Vendors
- **Product Management**: Add, edit, and delete products
- **Inventory Tracking**: Monitor stock levels and expiry dates
- **Order Management**: View and update order statuses
- **Dashboard Analytics**: Track total products, quantities, and expiring items

### For Customers
- **Product Discovery**: Browse and search products by name or vendor
- **Smart Filtering**: Filter by vendor, freshness, and expiry dates
- **Shopping Cart**: Add items, update quantities, and manage cart
- **Order Tracking**: Place orders and track their status

### General Features
- **User Authentication**: Secure login/register for vendors and customers
- **Responsive Design**: Modern, mobile-friendly interface
- **Image Support**: Upload and display product images
- **Date Tracking**: Monitor manufacture and expiry dates
- **Real-time Updates**: Dynamic inventory and cart management

## 🛠️ Technology Stack

### Backend (Flask)
- **Flask**: Web framework
- **SQLAlchemy**: Database ORM
- **Flask-Login**: User session management
- **SQLite**: Database (easily replaceable with PostgreSQL/MySQL)

### Frontend (React)
- **React 18**: Modern UI framework
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Utility-first styling
- **Lucide React**: Beautiful icons

## 📦 Installation & Setup

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Backend Setup (Flask)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd product-listing-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Fix database schema (if needed)**
   ```bash
   python database_fix.py
   ```

5. **Run the Flask application**
   ```bash
   python app.py
   ```

The Flask backend will be available at `http://localhost:8080`

### Frontend Setup (React)

1. **Install dependencies**
   ```bash
   npm install
   ```

2. **Start development server**
   ```bash
   npm run dev
   ```

The React frontend will be available at `http://localhost:5173`

## 🗄️ Database Schema

### Users Table
- `id`: Primary key
- `uuid`: Unique identifier
- `username`: User's display name
- `email`: User's email address
- `phone`: Contact number
- `password`: Hashed password
- `user_type`: 'vendor' or 'customer'
- `created_at`: Registration timestamp

### Products Table
- `id`: Primary key
- `product_name`: Product name
- `product_description`: Brief description
- `product_quantity`: Available stock
- `price`: Product price
- `manufacture_date`: When product was made
- `expiry_date`: When product expires
- `product_image`: Image filename
- `vendor_id`: Foreign key to users table
- `created_at`: Creation timestamp
- `updated_at`: Last modification timestamp

### Orders Table
- `id`: Primary key
- `order_number`: Unique order identifier
- `customer_id`: Foreign key to users table
- `total_amount`: Order total
- `status`: Order status (pending, confirmed, delivered, cancelled)
- `created_at`: Order timestamp
- `updated_at`: Last status update

### Order Items Table
- `id`: Primary key
- `order_id`: Foreign key to orders table
- `product_id`: Foreign key to products table
- `quantity`: Ordered quantity
- `price_per_unit`: Price at time of order
- `total_price`: Line total

### Cart Table
- `id`: Primary key
- `customer_id`: Foreign key to users table
- `product_id`: Foreign key to products table
- `quantity`: Cart quantity
- `created_at`: Added to cart timestamp

## 🔧 Database Issues & Solutions

If you encounter the error `no such column: product.price`, run the database fix script:

```bash
python database_fix.py
```

This script will:
1. Create a backup of your existing database
2. Add the missing `price` column
3. Update existing products with default prices
4. Verify the table structure

## 🎨 UI/UX Features

### Modern Design
- Clean, professional interface
- Consistent color scheme and typography
- Smooth animations and transitions
- Responsive grid layouts

### User Experience
- Intuitive navigation
- Clear visual feedback
- Loading states and error handling
- Mobile-optimized interface

### Accessibility
- Semantic HTML structure
- Keyboard navigation support
- Screen reader friendly
- High contrast ratios

## 🚀 Deployment

### Flask Backend
1. Set up production WSGI server (Gunicorn, uWSGI)
2. Configure environment variables
3. Set up reverse proxy (Nginx)
4. Use production database (PostgreSQL)

### React Frontend
1. Build production bundle: `npm run build`
2. Serve static files through CDN or web server
3. Configure API endpoints for production

## 🔐 Security Features

- Password hashing with Werkzeug
- SQL injection prevention with SQLAlchemy ORM
- File upload validation
- User session management
- CSRF protection ready

## 📱 API Endpoints

### Authentication
- `POST /register` - User registration
- `POST /login` - User login
- `GET /logout` - User logout

### Products
- `GET /customer` - Browse products (customers)
- `GET /vendor` - Vendor dashboard
- `POST /add_product` - Add new product
- `POST /edit_product/<id>` - Edit product
- `GET /delete_product/<id>` - Delete product

### Cart & Orders
- `POST /add_to_cart/<product_id>` - Add to cart
- `GET /cart` - View cart
- `POST /update_cart/<cart_id>` - Update cart item
- `GET /remove_from_cart/<cart_id>` - Remove from cart
- `POST /checkout` - Place order
- `GET /my_orders` - Customer orders
- `GET /vendor_orders` - Vendor orders

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

If you encounter any issues:

1. Check the database fix script for schema issues
2. Verify all dependencies are installed
3. Check the console for error messages
4. Review the Flask logs for backend issues

## 🔮 Future Enhancements

- Payment gateway integration
- Email notifications
- Advanced search and filtering
- Product reviews and ratings
- Inventory alerts
- Analytics dashboard
- Mobile app
- Multi-vendor marketplace features