#!/usr/bin/env python3
"""
Database Migration Script for Product Listing System
This script fixes the missing 'price' column in the product table.
"""

import sqlite3
import os
from datetime import datetime   

def backup_database(db_path):
    """Create a backup of the existing database"""
    if os.path.exists(db_path):
        backup_path = f"{db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        import shutil
        shutil.copy2(db_path, backup_path)
        print(f"Database backed up to: {backup_path}")
        return backup_path
    return None

def check_column_exists(cursor, table_name, column_name):
    """Check if a column exists in a table"""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [column[1] for column in cursor.fetchall()]
    return column_name in columns

def add_price_column(db_path):
    """Add the price column to the product table if it doesn't exist"""
    try:
        # Create backup first
        backup_path = backup_database(db_path)
        
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if price column exists
        if not check_column_exists(cursor, 'product', 'price'):
            print("Adding 'price' column to product table...")
            
            # Add the price column with default value
            cursor.execute("""
                ALTER TABLE product 
                ADD COLUMN price REAL NOT NULL DEFAULT 0.0
            """)
            
            # Update existing products with sample prices (you can modify this)
            cursor.execute("""
                UPDATE product 
                SET price = 9.99 
                WHERE price = 0.0
            """)
            
            conn.commit()
            print("✅ Successfully added 'price' column to product table")
            print("✅ Updated existing products with default price of $9.99")
            print("⚠️  You may want to update the prices manually for existing products")
            
        else:
            print("✅ 'price' column already exists in product table")
        
        # Verify the table structure
        cursor.execute("PRAGMA table_info(product)")
        columns = cursor.fetchall()
        print("\nCurrent product table structure:")
        for column in columns:
            print(f"  - {column[1]} ({column[2]})")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if backup_path and os.path.exists(backup_path):
            print(f"You can restore from backup: {backup_path}")
        return False
    
    return True

def add_qr_code_column(db_path):
    """Add the qr_code column to the product table if it doesn't exist"""
    try:
        # Create backup first
        backup_path = backup_database(db_path)
        
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if qr_code column exists
        if not check_column_exists(cursor, 'product', 'qr_code'):
            print("Adding 'qr_code' column to product table...")
            
            # Add the qr_code column (nullable)
            cursor.execute("""
                ALTER TABLE product 
                ADD COLUMN qr_code VARCHAR(200)
            """)
            
            conn.commit()
            print("✅ Successfully added 'qr_code' column to product table")
        else:
            print("✅ 'qr_code' column already exists in product table")
        
        # Verify the table structure
        cursor.execute("PRAGMA table_info(product)")
        columns = cursor.fetchall()
        print("\nCurrent product table structure:")
        for column in columns:
            print(f"  - {column[1]} ({column[2]})")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if backup_path and os.path.exists(backup_path):
            print(f"You can restore from backup: {backup_path}")
        return False
    
    return True

def create_fresh_database(db_path):
    """Create a fresh database with the correct schema"""
    try:
        # Remove existing database
        if os.path.exists(db_path):
            backup_database(db_path)
            os.remove(db_path)
            print(f"Removed existing database: {db_path}")
        
        # Create new database with correct schema
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create user table
        cursor.execute("""
            CREATE TABLE user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uuid VARCHAR(36) UNIQUE NOT NULL,
                username VARCHAR(80) UNIQUE NOT NULL,
                email VARCHAR(120) UNIQUE NOT NULL,
                phone VARCHAR(20) NOT NULL,
                password VARCHAR(200) NOT NULL,
                user_type VARCHAR(20) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create product table with price column
        cursor.execute("""
            CREATE TABLE product (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name VARCHAR(100) NOT NULL,
                product_description VARCHAR(200),
                product_quantity INTEGER NOT NULL,
                price REAL NOT NULL DEFAULT 0.0,
                manufacture_date DATE NOT NULL,
                expiry_date DATE NOT NULL,
                product_image VARCHAR(200),
                vendor_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (vendor_id) REFERENCES user (id)
            )
        """)
        
        # Create order table
        cursor.execute("""
            CREATE TABLE "order" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number VARCHAR(20) UNIQUE NOT NULL,
                customer_id INTEGER NOT NULL,
                total_amount REAL NOT NULL DEFAULT 0.0,
                status VARCHAR(20) NOT NULL DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES user (id)
            )
        """)
        
        # Create order_item table
        cursor.execute("""
            CREATE TABLE order_item (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                price_per_unit REAL NOT NULL,
                total_price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES "order" (id),
                FOREIGN KEY (product_id) REFERENCES product (id)
            )
        """)
        
        # Create cart table
        cursor.execute("""
            CREATE TABLE cart (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES user (id),
                FOREIGN KEY (product_id) REFERENCES product (id),
                UNIQUE(customer_id, product_id)
            )
        """)
        
        conn.commit()
        conn.close()
        
        print("✅ Successfully created fresh database with correct schema")
        return True
        
    except Exception as e:
        print(f"❌ Error creating fresh database: {e}")
        return False

def main():
    """Main function to fix the database"""
    print("🔧 Product Listing System - Database Fix Tool")
    print("=" * 50)
    
    # Database paths to check
    db_paths = [
        'instance/product_listing.db',
        'product_listing.db',
        'app.db'
    ]
    
    # Find existing database
    db_path = None
    for path in db_paths:
        if os.path.exists(path):
            db_path = path
            break
    
    if not db_path:
        print("No existing database found. Creating new database...")
        db_path = 'instance/product_listing.db'
        
        # Create instance directory if it doesn't exist
        os.makedirs('instance', exist_ok=True)
        
        if create_fresh_database(db_path):
            print(f"✅ New database created at: {db_path}")
        else:
            print("❌ Failed to create new database")
            return
    else:
        print(f"Found existing database: {db_path}")
        
        # Try to add the missing column
        if not add_price_column(db_path):
            print("\n🔄 Attempting to create fresh database...")
            if create_fresh_database(db_path):
                print("✅ Fresh database created successfully")
            else:
                print("❌ Failed to create fresh database")
                return
        # Add qr_code column
        add_qr_code_column(db_path)
    
    print("\n🎉 Database fix completed!")
    print("\nNext steps:")
    print("1. Restart your Flask application")
    print("2. Register new users and add products")
    print("3. If you had existing data, you may need to re-enter it")
    print("\nThe application should now work without the 'price' column error.")

if __name__ == "__main__":
    main()