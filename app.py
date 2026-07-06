from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

def get_db_connection():
    conn = sqlite3.connect('food_tracker.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS food_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            quantity INTEGER DEFAULT 1,
            category TEXT DEFAULT 'Other',
            status TEXT DEFAULT 'active'
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    conn = get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Get items sorted by expiry date
    items = conn.execute('''
        SELECT *, 
        (julianday(expiry_date) - julianday('now')) AS days_left
        FROM food_items 
        WHERE status = 'active'
        ORDER BY expiry_date
    ''').fetchall()
    
    # Get alert counts
    expired_count = conn.execute('''
        SELECT COUNT(*) FROM food_items 
        WHERE expiry_date < ? AND status = 'active'
    ''', (today,)).fetchone()[0]
    
    expiring_soon_count = conn.execute('''
        SELECT COUNT(*) FROM food_items 
        WHERE expiry_date BETWEEN ? AND date(?, '+3 days')
        AND status = 'active'
    ''', (today, today)).fetchone()[0]
    
    conn.close()
    return render_template('index.html', 
                         items=items,
                         expired_count=expired_count,
                         expiring_soon_count=expiring_soon_count)

@app.route('/add', methods=['POST'])
def add_item():
    name = request.form['name']
    expiry_date = request.form['expiry_date']
    quantity = request.form.get('quantity', 1)
    category = request.form.get('category', 'Other')
    
    if not name or not expiry_date:
        flash('Name and expiry date are required!', 'error')
        return redirect(url_for('index'))
    
    try:
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO food_items (name, expiry_date, quantity, category)
            VALUES (?, ?, ?, ?)
        ''', (name, expiry_date, quantity, category))
        conn.commit()
        conn.close()
        flash('Item added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding item: {str(e)}', 'error')
    
    return redirect(url_for('index'))

@app.route('/mark_consumed/<int:item_id>')
def mark_consumed(item_id):
    try:
        conn = get_db_connection()
        conn.execute('''
            UPDATE food_items SET status = 'consumed' 
            WHERE id = ?
        ''', (item_id,))
        conn.commit()
        conn.close()
        flash('Item marked as consumed!', 'success')
    except Exception as e:
        flash(f'Error updating item: {str(e)}', 'error')
    
    return redirect(url_for('index'))

@app.route('/delete/<int:item_id>')
def delete_item(item_id):
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM food_items WHERE id = ?', (item_id,))
        conn.commit()
        conn.close()
        flash('Item deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting item: {str(e)}', 'error')
    
    return redirect(url_for('index'))

@app.route('/report')
def generate_report():
    conn = get_db_connection()
    
    # Get counts
    consumed = conn.execute('''
        SELECT COUNT(*) FROM food_items 
        WHERE status = 'consumed'
    ''').fetchone()[0]
    
    wasted = conn.execute('''
        SELECT COUNT(*) FROM food_items 
        WHERE status = 'active' AND expiry_date < date('now')
    ''').fetchone()[0]
    
    active = conn.execute('''
        SELECT COUNT(*) FROM food_items 
        WHERE status = 'active'
    ''').fetchone()[0]
    
    # Get categories breakdown
    categories = conn.execute('''
        SELECT category, COUNT(*) as count 
        FROM food_items 
        GROUP BY category 
        ORDER BY count DESC
    ''').fetchall()
    
    conn.close()
    return render_template('report.html',
                         consumed=consumed,
                         wasted=wasted,
                         active=active,
                         categories=categories)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)