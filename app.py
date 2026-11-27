from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import db

app = Flask(__name__)
app.secret_key = "super_secret_key_polka"


def get_products_with_favorites():
    conn = db.get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    user_favorites = []
    if 'user_id' in session:
        cursor.execute("SELECT product_id FROM favorites WHERE user_id = %s", (session['user_id'],))
        user_favorites = [row['product_id'] for row in cursor.fetchall()]

    cursor.close()
    conn.close()
    return products, user_favorites

@app.route('/')
def index():
    products, favorites = get_products_with_favorites()
    return render_template('index.html', products=products, favorites=favorites)

@app.route('/katalog')
def katalog():
    products, favorites = get_products_with_favorites()
    return render_template('katalog.html', products=products, favorites=favorites)

@app.route('/favorites')
def favorites_page():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = db.get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.* FROM products p
        JOIN favorites f ON p.id = f.product_id
        WHERE f.user_id = %s
    """, (session['user_id'],))
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('favorites.html', products=products)

@app.route('/news')
def news():
    return render_template('news.html')

@app.route('/o-nas')
def onas():
    return render_template('o-nas.html')

@app.route('/account')
def account_choice():
    return render_template('auth_choice.html')

@app.route('/api/favorites/<int:product_id>', methods=['POST'])
def toggle_favorite(product_id):
    if 'user_id' not in session:
        return jsonify({"error": "auth"}), 401
    user_id = session['user_id']
    conn = db.get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id FROM favorites WHERE user_id = %s AND product_id = %s", (user_id, product_id))
    existing = cursor.fetchone()
    if existing:
        cursor.execute("DELETE FROM favorites WHERE id = %s", (existing['id'],))
        action = "removed"
    else:
        cursor.execute("INSERT INTO favorites (user_id, product_id) VALUES (%s, %s)", (user_id, product_id))
        action = "added"
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status": action})

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        conn = db.get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return render_template('register.html', error='Ten email jest już zajęty.')

        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
            (username, email, generate_password_hash(password))
        )
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('login'))

    return render_template('register.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = db.get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            return redirect(url_for('index'))
        else:
            error = "Błędny email lub hasło. Spróbuj ponownie."

    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)