from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

conn = sqlite3.connect("system.db")
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        hash TEXT NOT NULL
    )
    """)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        quantity INTEGER NOT NULL,
        category TEXT,
        added TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

conn.commit()



@app.route("/register.html", methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm = request.form.get('confirm')

        if not username:
            return render_template("error.html", error="Username Missed")
        elif not password:
            return render_template("error.html", error="Password Missed")
        elif not confirm:
            return render_template("error.html", error="Confirmation Missed")
        elif password != confirm:
            return render_template("error.html", error="Passwords Don't Match")

        conn = sqlite3.connect("system.db")
        cursor = conn.cursor()

        rows = cursor.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
         ).fetchall()


        if len(rows) != 0:
            conn.close()
            return render_template("error.html", error="Username already exists")
        else:
            cursor.execute(
            "INSERT INTO users (username, hash) VALUES (?, ?)",
            (username, generate_password_hash(password))
        )
            conn.commit()

            user_id = cursor.lastrowid
            session["user_id"] = user_id

            conn.close()

        return redirect("/products.html")

    return render_template("register.html")



@app.route("/login.html", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username:
            return render_template("error.html", error="Username Missed")
        elif not password:
            return render_template("error.html", error="Password Missed")
        
        conn = sqlite3.connect("system.db")
        cursor = conn.cursor()

        row = cursor.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        
        if row is None:
            return render_template("error.html", error="Invalid Username or Password")
        
        user_hash = row[2]
        
        if not check_password_hash(user_hash, password):
            return render_template("error.html", error="Invalid Username or Password")
        
        session["user_id"] = row[0]
        conn.close()

        return redirect("/products.html")

    return render_template("login.html")



@app.route("/add.html", methods=['GET', 'POST'])
def add():
    if "user_id" not in session:
        return redirect("/login")
    
    conn = sqlite3.connect("system.db")
    cursor = conn.cursor()
    
    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        quantity = request.form.get('quantity')
        category = request.form.get('category')
        added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not name or not price  or not quantity  or not category:
            return render_template("error.html", error="Missing Information")

        cursor.execute(
            "INSERT INTO products (user_id, name, price, quantity, category, added) VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], name, price, quantity, category, added)
            )
        
        conn.commit()

        return redirect("/products.html")
    
    return render_template("add.html")



@app.route("/products.html")
def products():
    conn = sqlite3.connect("system.db")
    cursor = conn.cursor()

    products = cursor.execute(
        "SELECT * FROM products WHERE user_id = ?  ORDER BY datetime(added) DESC",
        (session["user_id"],)).fetchall()

    return render_template("products.html", products=products)



@app.route("/delete/<int:id>")
def delete(id):
    conn = sqlite3.connect("system.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return redirect("/products.html")



@app.route("/dashboard.html")
def dashboard():
    conn = sqlite3.connect("system.db")
    cursor = conn.cursor()

    products = cursor.execute(
        "SELECT * FROM products WHERE user_id = ?  ORDER BY datetime(added) DESC LIMIT 5",
        (session["user_id"],)).fetchall()
    
    totalProducts = cursor.execute(
        "SELECT count(*) FROM products WHERE user_id = ? ",
        (session["user_id"],)).fetchone()[0]
    
    totalInventory = cursor.execute(
        "SELECT SUM(quantity) FROM products WHERE user_id = ?",
        (session["user_id"],)
        ).fetchone()[0] or 0
    
    totalValue = cursor.execute(
        "SELECT SUM(quantity * price) FROM products WHERE user_id = ?",
        (session["user_id"],)
        ).fetchone()[0] or 0
    

    return render_template("dashboard.html",
     products=products, totalProducts=totalProducts, totalInventory=totalInventory, totalValue=totalValue)



@app.route("/edit/<int:id>", methods=['GET', 'POST'])
def edit(id):
    conn = sqlite3.connect("system.db")
    cursor = conn.cursor()

    products = cursor.execute(
        "SELECT * FROM products WHERE id = ? AND user_id = ?",
        (id , session["user_id"])).fetchone()
    
    if request.method == 'POST':
        name = request.form.get("product-name")
        price = request.form.get("price")
        quantity = request.form.get("quantity")
        category = request.form.get("category")
        added = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if not name or not price  or not quantity  or not category:
            return render_template("error.html", error="Missing Information")
        
        cursor.execute(
            "DELETE FROM products WHERE id = ? AND user_id = ?",
            (id, session["user_id"])
            )
        cursor.execute(
            "INSERT INTO products (user_id, name, price, quantity, category, added) VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], name, price, quantity, category, added)
            )
        
        conn.commit()

        return redirect("/products.html")
    
    return render_template("edit.html", products=products)



@app.route("/")
def index():
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == '__main__':
    app.run(debug=True)
