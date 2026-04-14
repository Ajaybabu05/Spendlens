from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
from functools import wraps
import json
import os
from werkzeug.utils import secure_filename
from receipt_ocr_tesseract import process_receipt_image

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Change this in production
# File upload configuration
UPLOAD_FOLDER = os.path.join('static', 'uploads', 'receipts')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Create upload folder if it doesn't exist - IMPORTANT!
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    print(f"Created upload directory: {UPLOAD_FOLDER}")
# Database setup
DATABASE = 'spendlens.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            );
            
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                month TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, category, month)
            );
            
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                color TEXT DEFAULT '#3B82F6',
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, name)
            );
        ''')
        db.commit()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        db = get_db()
        
        # Check if user exists
        if db.execute('SELECT id FROM users WHERE username = ? OR email = ?', 
                     (username, email)).fetchone():
            flash('Username or email already exists!', 'error')
            return redirect(url_for('register'))
        
        # Create user
        hashed_password = generate_password_hash(password)
        db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                  (username, email, hashed_password))
        db.commit()
        
        # Create default categories
        user = db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        default_categories = [
            ('Food & Dining', '#EF4444'),
            ('Transportation', '#F59E0B'),
            ('Shopping', '#8B5CF6'),
            ('Entertainment', '#EC4899'),
            ('Bills & Utilities', '#3B82F6'),
            ('Healthcare', '#10B981'),
            ('Education', '#6366F1'),
            ('Others', '#6B7280')
        ]
        
        for cat_name, color in default_categories:
            db.execute('INSERT INTO categories (user_id, name, color) VALUES (?, ?, ?)',
                      (user['id'], cat_name, color))
        db.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    user_id = session['user_id']
    
    # Get current month expenses
    current_month = datetime.now().strftime('%Y-%m')
    
    # Total expenses this month
    total = db.execute('''
        SELECT COALESCE(SUM(amount), 0) as total 
        FROM expenses 
        WHERE user_id = ? AND strftime('%Y-%m', date) = ?
    ''', (user_id, current_month)).fetchone()
    
    # Category breakdown
    categories = db.execute('''
        SELECT e.category, COALESCE(SUM(e.amount), 0) as total, c.color
        FROM expenses e
        LEFT JOIN categories c ON e.category = c.name AND c.user_id = ?
        WHERE e.user_id = ? AND strftime('%Y-%m', e.date) = ?
        GROUP BY e.category
        ORDER BY total DESC
    ''', (user_id, user_id, current_month)).fetchall()
    
    # Recent expenses
    recent = db.execute('''
        SELECT * FROM expenses 
        WHERE user_id = ? 
        ORDER BY date DESC, created_at DESC 
        LIMIT 10
    ''', (user_id,)).fetchall()
    
    # Get all categories for the add expense form
    all_categories = db.execute('''
        SELECT name, color FROM categories WHERE user_id = ? ORDER BY name
    ''', (user_id,)).fetchall()
    
    return render_template('dashboard.html', 
                         total=total['total'],
                         categories=categories,
                         recent=recent,
                         all_categories=all_categories
                         )


@app.route('/add-expense', methods=['POST'])
@login_required
def add_expense():
    db = get_db()
    user_id = session['user_id']
    
    receipt_image = None
    
    # Check if receipt was uploaded
    if 'receipt' in request.files:
        file = request.files['receipt']
        if file and file.filename and allowed_file(file.filename):
            try:
                # Save file
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                unique_filename = f"{user_id}_{timestamp}_{filename}"
                
                # Create absolute path to upload directory
                base_dir = os.path.abspath(os.path.dirname(__file__))
                upload_dir = os.path.join(base_dir, 'static', 'uploads', 'receipts')
                
                # Create directory if it doesn't exist
                os.makedirs(upload_dir, exist_ok=True)
                
                # Full file path
                filepath = os.path.join(upload_dir, unique_filename)
                
                # Save the file
                file.save(filepath)
                print(f"DEBUG: File saved to {filepath}")
                
                receipt_image = f"uploads/receipts/{unique_filename}"
                
                # Process receipt with OCR
                ocr_result = process_receipt_image(filepath)
                
                if ocr_result['success'] and ocr_result.get('amount'):
                    # Use OCR data, but allow manual override from form
                    amount = request.form.get('amount') or ocr_result.get('amount')
                    category = request.form.get('category') or ocr_result.get('category', 'Other')
                    description = request.form.get('description') or ocr_result.get('description', '')
                    date = request.form.get('date') or ocr_result.get('date')
                    
                    # Flash success message with extracted data
                    flash(f"✓ Receipt processed! Amount: ₹{amount}, Category: {category}", 'success')
                else:
                    # OCR failed, use manual entry
                    flash('Could not read receipt automatically. Please enter details manually.', 'warning')
                    amount = request.form.get('amount')
                    category = request.form.get('category')
                    description = request.form.get('description', '')
                    date = request.form.get('date')
                    
            except Exception as e:
                print(f"ERROR saving receipt: {e}")
                flash(f'Error uploading receipt: {str(e)}. Please enter details manually.', 'error')
                receipt_image = None
                amount = request.form.get('amount')
                category = request.form.get('category')
                description = request.form.get('description', '')
                date = request.form.get('date')
        else:
            # No valid file
            amount = request.form.get('amount')
            category = request.form.get('category')
            description = request.form.get('description', '')
            date = request.form.get('date')
    else:
        # No receipt uploaded, use manual entry
        amount = request.form.get('amount')
        category = request.form.get('category')
        description = request.form.get('description', '')
        date = request.form.get('date')
    
    try:
        db.execute('''
            INSERT INTO expenses (user_id, amount, category, description, date, receipt_image)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, amount, category, description, date, receipt_image))
        db.commit()
        flash('Expense added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding expense: {str(e)}', 'error')
    
    if request.referrer and 'expenses' in request.referrer:
        return redirect(url_for('expenses'))
    return redirect(url_for('dashboard'))

@app.route('/receipt/<int:expense_id>')
@login_required
def view_receipt(expense_id):
    """View receipt image for an expense"""
    db = get_db()
    expense = db.execute('''
        SELECT receipt_image FROM expenses 
        WHERE id = ? AND user_id = ?
    ''', (expense_id, session['user_id'])).fetchone()
    
    if expense and expense['receipt_image']:
        return render_template('view_receipt.html', 
                             receipt_path=expense['receipt_image'],
                             expense_id=expense_id)
    else:
        flash('No receipt found for this expense', 'error')
        return redirect(url_for('expenses'))
    
@app.route('/delete-receipt/<int:expense_id>', methods=['POST'])
@login_required
def delete_receipt(expense_id):
    """Delete receipt image for an expense"""
    db = get_db()
    expense = db.execute('''
        SELECT receipt_image FROM expenses 
        WHERE id = ? AND user_id = ?
    ''', (expense_id, session['user_id'])).fetchone()
    
    if expense and expense['receipt_image']:
        # Delete file from filesystem
        filepath = os.path.join('static', expense['receipt_image'])
        if os.path.exists(filepath):
            os.remove(filepath)
        
        # Update database
        db.execute('''
            UPDATE expenses 
            SET receipt_image = NULL 
            WHERE id = ? AND user_id = ?
        ''', (expense_id, session['user_id']))
        db.commit()
        
        flash('Receipt deleted successfully!', 'success')
    
    return redirect(url_for('expenses'))


@app.route('/process-receipt', methods=['POST'])
@login_required
def process_receipt():
    """AJAX endpoint to process receipt and return data"""
    if 'receipt' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'})
    
    file = request.files['receipt']
    if not file or not file.filename or not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'Invalid file'})
    
    # Save temporarily
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    unique_filename = f"{session['user_id']}_{timestamp}_{filename}"
    temp_filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file.save(temp_filepath)
    result = process_receipt_image(temp_filepath)
    if result['success']:
        return jsonify({
            'success': True,
            'amount': result.get('amount'),
            'category': result.get('category'),
            'description': result.get('description'),
            'date': result.get('date'),
            'filename': unique_filename
        })
    else:
        # Delete failed file
        os.remove(temp_filepath)
        return jsonify({'success': False, 'error': result.get('error', 'Processing failed')})
    



@app.route('/delete-expense/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    db = get_db()
    db.execute('DELETE FROM expenses WHERE id = ? AND user_id = ?', 
              (expense_id, session['user_id']))
    db.commit()
    
    flash('Expense deleted successfully!', 'success')
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/analytics')
@login_required
def analytics():
    db = get_db()
    user_id = session['user_id']
    
    # Get all categories
    all_categories = db.execute('''
        SELECT name, color FROM categories WHERE user_id = ? ORDER BY name
    ''', (user_id,)).fetchall()
    
    return render_template('analytics.html', all_categories=all_categories)

@app.route('/api/monthly-data')
@login_required
def monthly_data():
    db = get_db()
    user_id = session['user_id']
    
    # Get last 12 months of data
    data = db.execute('''
        SELECT strftime('%Y-%m', date) as month, 
               COALESCE(SUM(amount), 0) as total
        FROM expenses
        WHERE user_id = ?
        GROUP BY month
        ORDER BY month DESC
        LIMIT 12
    ''', (user_id,)).fetchall()
    
    result = {
        'months': [row['month'] for row in reversed(data)],
        'amounts': [float(row['total']) for row in reversed(data)]
    }
    
    return jsonify(result)

@app.route('/api/category-data')
@login_required
def category_data():
    db = get_db()
    user_id = session['user_id']
    current_month = datetime.now().strftime('%Y-%m')
    
    data = db.execute('''
        SELECT e.category, COALESCE(SUM(e.amount), 0) as total, c.color
        FROM expenses e
        LEFT JOIN categories c ON e.category = c.name AND c.user_id = ?
        WHERE e.user_id = ? AND strftime('%Y-%m', e.date) = ?
        GROUP BY e.category
        ORDER BY total DESC
    ''', (user_id, user_id, current_month)).fetchall()
    
    result = {
        'categories': [row['category'] for row in data],
        'amounts': [float(row['total']) for row in data],
        'colors': [row['color'] or '#3B82F6' for row in data]
    }
    
    return jsonify(result)

@app.route('/api/daily-spending')
@login_required
def daily_spending():
    db = get_db()
    user_id = session['user_id']
    current_month = datetime.now().strftime('%Y-%m')
    
    data = db.execute('''
        SELECT date, COALESCE(SUM(amount), 0) as total
        FROM expenses
        WHERE user_id = ? AND strftime('%Y-%m', date) = ?
        GROUP BY date
        ORDER BY date
    ''', (user_id, current_month)).fetchall()
    
    result = {
        'dates': [row['date'] for row in data],
        'amounts': [float(row['total']) for row in data]
    }
    
    return jsonify(result)

@app.route('/budget')
@login_required
def budget():
    db = get_db()
    user_id = session['user_id']
    current_month = datetime.now().strftime('%Y-%m')
    
    # Get budgets with spending
    budgets = db.execute('''
        SELECT b.id, b.category, b.amount as budget_amount, b.month,
               COALESCE(
                   (SELECT SUM(e.amount) 
                    FROM expenses e 
                    WHERE e.user_id = ? 
                    AND e.category = b.category 
                    AND strftime('%Y-%m', e.date) = b.month), 
                   0
               ) as spent,
               c.color
        FROM budgets b
        LEFT JOIN categories c ON b.category = c.name AND c.user_id = ?
        WHERE b.user_id = ? AND b.month = ?
        ORDER BY b.category
    ''', (user_id, user_id, user_id, current_month)).fetchall()
    
    # Get all categories
    all_categories = db.execute('''
        SELECT name, color FROM categories WHERE user_id = ? ORDER BY name
    ''', (user_id,)).fetchall()
    
    return render_template('budget.html', 
                         budgets=budgets, 
                         all_categories=all_categories,
                         current_month=current_month)

@app.route('/add-budget', methods=['POST'])
@login_required
def add_budget():
    user_id = session['user_id']
    category = request.form['category']
    amount = float(request.form['amount'])
    month = request.form.get('month', datetime.now().strftime('%Y-%m'))
    
    db = get_db()
    try:
        db.execute('''
            INSERT INTO budgets (user_id, category, amount, month)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, category, month) 
            DO UPDATE SET amount = ?
        ''', (user_id, category, amount, month, amount))
        db.commit()
        flash('Budget updated successfully!', 'success')
    except Exception as e:
        flash('Error updating budget!', 'error')
    
    return redirect(url_for('budget'))

@app.route('/api/forecast')
@login_required
def forecast():
    db = get_db()
    user_id = session['user_id']
    
    # Get last 6 months of data for trend analysis
    six_months_ago = (datetime.now() - timedelta(days=180)).strftime('%Y-%m')
    
    monthly_data = db.execute('''
        SELECT strftime('%Y-%m', date) as month, 
               COALESCE(SUM(amount), 0) as total
        FROM expenses
        WHERE user_id = ? AND strftime('%Y-%m', date) >= ?
        GROUP BY month
        ORDER BY month
    ''', (user_id, six_months_ago)).fetchall()
    
    # Simple linear regression for next 3 months
    if len(monthly_data) >= 3:
        amounts = [float(row['total']) for row in monthly_data]
        avg_spending = sum(amounts) / len(amounts)
        
        # Calculate trend
        trend = 0
        if len(amounts) >= 2:
            trend = (amounts[-1] - amounts[0]) / len(amounts)
        
        # Forecast next 3 months
        forecasts = []
        last_amount = amounts[-1] if amounts else avg_spending
        
        for i in range(1, 4):
            forecast_amount = last_amount + (trend * i)
            forecast_month = (datetime.now() + timedelta(days=30*i)).strftime('%Y-%m')
            forecasts.append({
                'month': forecast_month,
                'amount': round(max(0, forecast_amount), 2)
            })
        
        return jsonify({
            'forecast': forecasts,
            'average': round(avg_spending, 2),
            'trend': 'increasing' if trend > 0 else 'decreasing' if trend < 0 else 'stable'
        })
    
    return jsonify({'forecast': [], 'average': 0, 'trend': 'insufficient_data'})

@app.route('/expenses')
@login_required
def expenses():
    db = get_db()
    user_id = session['user_id']
    
    # Get all expenses
    all_expenses = db.execute('''
        SELECT * FROM expenses 
        WHERE user_id = ? 
        ORDER BY date DESC, created_at DESC
    ''', (user_id,)).fetchall()
    
    # Get all categories
    all_categories = db.execute('''
        SELECT name, color FROM categories WHERE user_id = ? ORDER BY name
    ''', (user_id,)).fetchall()
    
    return render_template('expenses.html', 
                         expenses=all_expenses,
                         all_categories=all_categories)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)