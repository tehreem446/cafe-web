import json
import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, session, request
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

MENU = {
    "Coffee": [
        {"name": "Espresso", "price": 250, "desc": "Strong and rich"},
        {"name": "Latte", "price": 350, "desc": "Smooth with steamed milk"},
        {"name": "Cappuccino", "price": 380, "desc": "Foamy and light"},
    ],
    "Food": [
        {"name": "Club Sandwich", "price": 550, "desc": "Chicken, egg and veggies"},
        {"name": "Pasta", "price": 650, "desc": "Creamy white sauce"},
    ],
    "Desserts": [
        {"name": "Brownie", "price": 300, "desc": "Warm chocolate brownie"},
        {"name": "Cheesecake", "price": 450, "desc": "Classic baked slice"},
    ],
}

def find_item(name):
    for items in MENU.values():
        for item in items:
            if item["name"] == name:
                return item
    return None

@app.route("/")
def home():
    cart = session.get("cart", {})
    count = sum(cart.values())
    return render_template("menu.html", menu=MENU, cart_count=count)

@app.route("/add/<name>")
def add(name):
    if find_item(name):
        cart = session.get("cart", {})
        cart[name] = cart.get(name, 0) + 1
        session["cart"] = cart
    return redirect(url_for("home"))
@app.route("/cart")
def cart_page():
    cart = session.get("cart", {})
    rows = []
    total = 0
    for name, qty in cart.items():
        item = find_item(name)
        if item:
            line_total = item["price"] * qty
            total += line_total
            rows.append({"name": name, "qty": qty, "price": item["price"], "line_total": line_total})
    return render_template("cart.html", rows=rows, total=total)

@app.route("/remove/<name>")
def remove(name):
    cart = session.get("cart", {})
    if name in cart:
        cart[name] -= 1
        if cart[name] <= 0:
            del cart[name]
        session["cart"] = cart
    return redirect(url_for("cart_page"))

@app.route("/clear")
def clear():
    session["cart"] = {}
    return redirect(url_for("cart_page"))
ORDERS_FILE = "orders.json"

def load_orders():
    if os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE) as f:
            return json.load(f)
    return []

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = session.get("cart", {})
    if not cart:
        return redirect(url_for("cart_page"))
    items = []
    total = 0
    for name, qty in cart.items():
        item = find_item(name)
        if item:
            total += item["price"] * qty
            items.append({"name": name, "qty": qty, "price": item["price"]})
    if request.method == "POST":
        customer = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        if not customer or not phone:
            return render_template("checkout.html", total=total, error="Please fill in your name and phone.")
        orders = load_orders()
        order = {
            "id": len(orders) + 1,
            "customer": customer,
            "phone": phone,
            "items": items,
            "total": total,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        orders.append(order)
        with open(ORDERS_FILE, "w") as f:
            json.dump(orders, f, indent=2)
        session["cart"] = {}
        return render_template("thanks.html", order=order)
    return render_template("checkout.html", total=total, error=None)
ADMIN_HASH = generate_password_hash(os.environ.get("ADMIN_PASSWORD", "cafe123"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        if check_password_hash(ADMIN_HASH, request.form.get("password", "")):
            session["admin"] = True
            return redirect(url_for("admin"))
        error = "Wrong password."
    return render_template("admin_login.html", error=error)

@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    orders = load_orders()
    revenue = sum(o["total"] for o in orders)
    return render_template("admin.html", orders=orders[::-1], count=len(orders), revenue=revenue)

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("home"))
if __name__ == "__main__":
    app.run(debug=True)