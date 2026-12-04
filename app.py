import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user,
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "zenvora-secret-key-2026")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///zenvora.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

ORDER_STAGES = ["Confirmed", "Packed", "Shipped", "Delivered"]


# -------------------- MODELS --------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(30), default="")
    address = db.Column(db.Text, default="")
    is_admin = db.Column(db.Boolean, default=False)
    orders = db.relationship("Order", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=20)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, default="")
    image = db.Column(db.Text, default="")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    items_summary = db.Column(db.Text, nullable=False)
    total_amount = db.Column(db.Integer, nullable=False)
    payment_method = db.Column(db.String(60), default="UPI / Demo Pay")
    shipping_address = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(40), default="Confirmed")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# -------------------- SEED DATA --------------------
def seed_data():
    if not User.query.filter_by(email="admin@zenvora.com").first():
        admin = User(
            name="Zenvora Admin",
            email="admin@zenvora.com",
            is_admin=True,
            phone="9876543210",
            address="Zenvora Studio, Hyderabad",
        )
        admin.set_password("admin123")
        db.session.add(admin)

    if not Product.query.first():
        sample_products = [
            Product(
                name="Sunset Projection Lamp",
                price=1299,
                stock=25,
                category="Lighting",
                description="Warm golden hour ambient projector with 180-degree rotation.",
                image="https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Ceramic Aroma Diffuser",
                price=1499,
                stock=18,
                category="Aroma & Wellness",
                description="Matte stone-finish ultrasonic essential oil diffuser with warm glow.",
                image="https://images.unsplash.com/photo-1602928321679-560bb453f190?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Minimalist Fluted Vase Set",
                price=899,
                stock=30,
                category="Decor & Planters",
                description="Set of 2 Nordic ceramic ribbed vases for dried pampas & stems.",
                image="https://images.unsplash.com/photo-1581783898377-1c85bf937427?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Mushroom Glass Table Lamp",
                price=1899,
                stock=15,
                category="Lighting",
                description="Hand-blown striped murano-style glass lamp with 3 warm light modes.",
                image="https://images.unsplash.com/photo-1513506003901-1e6a229e2d15?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Amber Jar Candle",
                price=599,
                stock=40,
                category="Aroma & Wellness",
                description="Hand-poured soy wax candle with sandalwood and vanilla notes.",
                image="https://images.unsplash.com/photo-1603006905003-be475563bc59?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Terracotta Planter",
                price=699,
                stock=22,
                category="Decor & Planters",
                description="Breathable matte clay indoor pot with matching drainage saucer.",
                image="https://images.unsplash.com/photo-1485955900006-10f4d324d411?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Wooden Desk Bar",
                price=1199,
                stock=16,
                category="Desk & Aesthetic",
                description="Solid walnut monitor riser and desk organizer for clean workspaces.",
                image="https://images.unsplash.com/photo-1593642632823-8f785ba67e45?auto=format&fit=crop&w=600&q=80",
            ),
            Product(
                name="Travertine Coasters",
                price=499,
                stock=35,
                category="Decor & Planters",
                description="Set of 4 natural unpolished limestone drink coasters with cork backing.",
                image="https://images.unsplash.com/photo-1610701596007-11502861dcfa?auto=format&fit=crop&w=600&q=80",
            ),
        ]
        db.session.add_all(sample_products)

    db.session.commit()


def get_cart():
    return session.setdefault("cart", {})


def get_cart_count():
    return sum(get_cart().values())


@app.context_processor
def inject_globals():
    return {"cart_count": get_cart_count(), "order_stages": ORDER_STAGES}


# -------------------- STOREFRONT ROUTES --------------------
@app.route("/")
def index():
    search_query = request.args.get("q", "").strip()
    selected_category = request.args.get("category", "").strip()

    query = Product.query
    if search_query:
        like_term = f"%{search_query}%"
        query = query.filter(
            db.or_(
                Product.name.ilike(like_term),
                Product.description.ilike(like_term),
                Product.category.ilike(like_term),
            )
        )
    if selected_category:
        query = query.filter(Product.category.ilike(selected_category))

    products = query.order_by(Product.id.asc()).all()
    categories = [
        row[0]
        for row in db.session.query(Product.category).distinct().order_by(Product.category).all()
    ]

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        search_query=search_query,
        selected_category=selected_category,
    )


# -------------------- AUTH & PROFILE ROUTES --------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill out all required fields.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email is already registered. Please log in.", "warning")
            return redirect(url_for("login"))

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created successfully! Welcome to Zenvora.", "success")
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("index"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.name = request.form.get("name", current_user.name).strip()
        current_user.phone = request.form.get("phone", "").strip()
        current_user.address = request.form.get("address", "").strip()
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    return render_template("profile.html")


# -------------------- CART & CHECKOUT ROUTES --------------------
@app.route("/cart")
def cart():
    cart_data = get_cart()
    cart_items = []
    total_amount = 0

    for pid_str, qty in list(cart_data.items()):
        product = Product.query.get(int(pid_str))
        if product and qty > 0:
            subtotal = product.price * qty
            total_amount += subtotal
            cart_items.append({"product": product, "qty": qty, "subtotal": subtotal})
        else:
            cart_data.pop(pid_str, None)

    session.modified = True
    return render_template("cart.html", cart_items=cart_items, total_amount=total_amount)


@app.route("/cart/add/<int:product_id>")
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    cart_data = get_cart()
    key = str(product_id)
    cart_data[key] = cart_data.get(key, 0) + 1
    session.modified = True
    flash(f"Added '{product.name}' to your cart.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    qty = int(request.form.get("qty", 1))
    cart_data = get_cart()
    key = str(product_id)
    if qty > 0:
        cart_data[key] = qty
    else:
        cart_data.pop(key, None)
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:product_id>")
def remove_from_cart(product_id):
    cart_data = get_cart()
    cart_data.pop(str(product_id), None)
    session.modified = True
    flash("Item removed from cart.", "info")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_data = get_cart()
    if not cart_data:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("index"))

    cart_items = []
    total_amount = 0
    summary_parts = []

    for pid_str, qty in cart_data.items():
        product = Product.query.get(int(pid_str))
        if product and qty > 0:
            subtotal = product.price * qty
            total_amount += subtotal
            cart_items.append({"product": product, "qty": qty, "subtotal": subtotal})
            summary_parts.append(f"{product.name} x{qty}")

    if request.method == "POST":
        address = request.form.get("address", "").strip() or current_user.address
        payment_method = request.form.get("payment_method", "UPI / Demo Pay").strip()

        if not address:
            flash("Please provide a delivery address.", "danger")
            return redirect(url_for("checkout"))

        new_order = Order(
            user_id=current_user.id,
            items_summary=", ".join(summary_parts),
            total_amount=total_amount,
            payment_method=payment_method,
            shipping_address=address,
            status="Confirmed",
        )
        db.session.add(new_order)
        db.session.commit()

        session["cart"] = {}
        session.modified = True
        flash("Order placed successfully!", "success")
        return redirect(url_for("orders"))

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        total_amount=total_amount,
    )


@app.route("/orders")
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.id.desc()).all()
    all_products = Product.query.all()

    order_cards = []
    for order in user_orders:
        matched_images = []
        summary_lower = (order.items_summary or "").lower()
        for prod in all_products:
            if prod.name and prod.name.lower() in summary_lower:
                if prod.image and prod.image not in matched_images:
                    matched_images.append(prod.image)

        order_cards.append({
            "order": order,
            "images": matched_images,
        })

    return render_template("orders.html", order_cards=order_cards)


# -------------------- ADMIN ROUTES --------------------
@app.route("/admin", methods=["GET", "POST"])
@login_required
def admin():
    if not current_user.is_admin:
        flash("Admin access required.", "danger")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = int(request.form.get("price", 0))
        stock = int(request.form.get("stock", 20))
        category = request.form.get("category", "Decor & Planters").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        if name and price > 0:
            product = Product(
                name=name,
                price=price,
                stock=stock,
                category=category,
                description=description,
                image=image,
            )
            db.session.add(product)
            db.session.commit()
            flash(f"Product '{name}' added!", "success")
        else:
            flash("Please provide a valid product name and price.", "danger")
        return redirect(url_for("admin"))

    products = Product.query.order_by(Product.id.desc()).all()
    all_orders = Order.query.order_by(Order.id.desc()).all()
    return render_template("admin.html", products=products, orders=all_orders)


@app.route("/admin/product/delete/<int:product_id>")
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        flash("Admin access required.", "danger")
        return redirect(url_for("index"))

    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "info")
    return redirect(url_for("admin"))


@app.route("/admin/order/status/<int:order_id>", methods=["POST"])
@login_required
def update_order_status(order_id):
    if not current_user.is_admin:
        flash("Admin access required.", "danger")
        return redirect(url_for("index"))

    order = Order.query.get_or_404(order_id)
    new_status = request.form.get("status", "Confirmed")
    if new_status in ORDER_STAGES:
        order.status = new_status
        db.session.commit()
        flash(f"Order #{order.id} status updated to {new_status}.", "success")

    return redirect(url_for("admin"))


with app.app_context():
    db.create_all()
    seed_data()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
