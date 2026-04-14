"""
Migration script to add receipt_image column to expenses table
Run this file once to update your database schema
"""

import sqlite3

def add_receipt_column():
    conn = sqlite3.connect('spendlens.db')
    cursor = conn.cursor()
    
    try:
        # Add receipt_image column to expenses table
        cursor.execute('''
            ALTER TABLE expenses 
            ADD COLUMN receipt_image TEXT
        ''')
        
        conn.commit()
        print("✓ Successfully added receipt_image column to expenses table")
        
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("✓ receipt_image column already exists")
        else:
            print(f"✗ Error: {e}")
    
    finally:
        conn.close()

if __name__ == "__main__":
    add_receipt_column()