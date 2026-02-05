"""
Database Utilities - SQLite connection and query execution

Provides mock e-commerce data and query capabilities.
"""

import sqlite3
import os
from datetime import datetime, timedelta
import random

DATABASE_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "mock_store.db")


def get_connection():
    """Get a database connection."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


def execute_sql(query: str) -> list[dict]:
    """
    Execute a SQL query and return results as list of dicts.
    
    Args:
        query: SQL SELECT query
    
    Returns:
        List of row dictionaries
    """
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        return [{"error": str(e)}]
    finally:
        conn.close()


def init_mock_database():
    """Initialize the database with mock e-commerce data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create tables
    cursor.executescript("""
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS sales;
        DROP TABLE IF EXISTS customers;
        DROP TABLE IF EXISTS advertising;
        
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            stock_quantity INTEGER NOT NULL
        );
        
        CREATE TABLE sales (
            sale_id INTEGER PRIMARY KEY,
            product_id INTEGER,
            quantity INTEGER,
            revenue REAL,
            sale_date DATE,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        );
        
        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at DATE
        );
        
        CREATE TABLE advertising (
            ad_id INTEGER PRIMARY KEY,
            product_id INTEGER,
            spend REAL,
            impressions INTEGER,
            clicks INTEGER,
            sales REAL,
            date DATE,
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        );
    """)
    
    # Insert mock products
    products = [
        (1, "Wireless Earbuds Pro", "Electronics", 79.99, 35.00, 150),
        (2, "Bluetooth Speaker", "Electronics", 49.99, 22.00, 8),  # Low stock
        (3, "USB-C Hub", "Electronics", 39.99, 18.00, 200),
        (4, "Yoga Mat Premium", "Sports", 29.99, 12.00, 75),
        (5, "Resistance Bands Set", "Sports", 19.99, 8.00, 5),  # Low stock
        (6, "Water Bottle 32oz", "Sports", 24.99, 10.00, 120),
        (7, "Organic Coffee Beans", "Food", 18.99, 9.00, 300),
        (8, "Protein Powder", "Food", 34.99, 15.00, 85),
        (9, "Phone Case", "Accessories", 14.99, 5.00, 500),
        (10, "Laptop Stand", "Electronics", 44.99, 20.00, 60),
    ]
    cursor.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)",
        products
    )
    
    # Generate sales data for the past 90 days
    today = datetime.now().date()
    sales_data = []
    sale_id = 1
    
    for days_ago in range(90):
        sale_date = (today - timedelta(days=days_ago)).isoformat()
        # Random number of sales per day
        num_sales = random.randint(5, 25)
        
        for _ in range(num_sales):
            product = random.choice(products)
            quantity = random.randint(1, 3)
            revenue = product[3] * quantity
            sales_data.append((sale_id, product[0], quantity, revenue, sale_date))
            sale_id += 1
    
    cursor.executemany(
        "INSERT INTO sales VALUES (?, ?, ?, ?, ?)",
        sales_data
    )
    
    # Generate advertising data for the past 30 days
    ad_data = []
    ad_id = 1
    
    for days_ago in range(30):
        ad_date = (today - timedelta(days=days_ago)).isoformat()
        
        for product in products[:5]:  # Only top 5 products have ads
            spend = random.uniform(10, 100)
            impressions = int(spend * random.uniform(50, 150))
            clicks = int(impressions * random.uniform(0.01, 0.05))
            ad_sales = spend * random.uniform(2, 8)  # ROAS between 2-8
            
            ad_data.append((ad_id, product[0], spend, impressions, clicks, ad_sales, ad_date))
            ad_id += 1
    
    cursor.executemany(
        "INSERT INTO advertising VALUES (?, ?, ?, ?, ?, ?, ?)",
        ad_data
    )
    
    # Generate customers
    customers = [
        (i, f"Customer {i}", f"customer{i}@email.com", 
         (today - timedelta(days=random.randint(1, 365))).isoformat())
        for i in range(1, 101)
    ]
    cursor.executemany(
        "INSERT INTO customers VALUES (?, ?, ?, ?)",
        customers
    )
    
    conn.commit()
    conn.close()
    print(f"Mock database initialized at {DATABASE_PATH}")


if __name__ == "__main__":
    init_mock_database()
