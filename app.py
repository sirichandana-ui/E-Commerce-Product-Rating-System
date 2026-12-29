from flask import Flask, render_template, request, redirect, flash, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid
from werkzeug.utils import secure_filename
DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "database.db"
)

print("DATABASE LOCATION:", DATABASE)
app = Flask(__name__)
# Product image upload settings
UPLOAD_FOLDER = os.path.join(
    app.root_path, "static", "uploads"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS = {
    "jpg", "jpeg", "png", "webp"
}


def allowed_image(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_IMAGE_EXTENSIONS
    )
def create_products_table():

    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            overall_rating REAL DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def add_product_image_column():

    conn = sqlite3.connect(DATABASE)

    columns = [
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(products)"
        ).fetchall()
    ]

    if "image_filename" not in columns:
        conn.execute("""
            ALTER TABLE products
            ADD COLUMN image_filename TEXT
        """)

    conn.commit()
    conn.close()


create_products_table()
add_product_image_column()
def add_product_image_column():
    conn = sqlite3.connect(DATABASE)

    columns = [
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(products)"
        ).fetchall()
    ]

    if "image_filename" not in columns:
        conn.execute(
            "ALTER TABLE products ADD COLUMN image_filename TEXT"
        )

    conn.commit()
    conn.close()


    add_product_image_column()
    conn.commit()
    conn.close()


create_products_table()
app.secret_key = "my_secret_key"

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect("/register")

        conn = sqlite3.connect(DATABASE)

        try:
            hashed_password = generate_password_hash(password)

            conn.execute("""
                INSERT INTO customers (name, email, phone, password)
                VALUES (?, ?, ?, ?)
            """, (name, email, phone, hashed_password))

            conn.commit()
            flash("Registration successful!")
            return redirect("/")

        except sqlite3.IntegrityError:
            flash("Email already exists!")
            return redirect("/register")

        finally:
            conn.close()

    return render_template("register.html")
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row

        customer = conn.execute(
            "SELECT * FROM customers WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if customer and check_password_hash(customer["password"], password):

            session["customer_id"] = customer["customer_id"]
            session["customer_name"] = customer["name"]

            flash("Login successful!")
            return redirect("/dashboard")

        else:
            flash("Invalid email or password!")
            return redirect("/login")

    return render_template("login.html")
@app.route("/dashboard")
def dashboard():

    if "customer_id" not in session:
        return redirect("/login")

    return render_template(
        "customer_dashboard.html",
        name=session["customer_name"]
    )


@app.route("/logout")
def logout():

    session.clear()
    flash("You have logged out successfully!")

    return redirect("/login")
def add_sample_products():
    conn = sqlite3.connect(DATABASE)
    count = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if count == 0:
        products = [
            ("Laptop", "Electronics", 45000),
            ("Mobile Phone", "Electronics", 15000),
            ("Headphones", "Electronics", 2000),
            ("Smart Watch", "Accessories", 3000),
            ("School Bag", "Accessories", 1000)
        ]

        conn.executemany("""
            INSERT INTO products
            (product_name, category, price)
            VALUES (?, ?, ?)
        """, products)

        conn.commit()

    conn.close()


add_sample_products()
@app.route("/products")
def products():

    if "customer_id" not in session:
        return redirect("/login")

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    sort = request.args.get("sort", "default")

    conn =sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    query = "SELECT * FROM products WHERE 1=1"
    values = []

    if search:
        query += " AND product_name LIKE ?"
        values.append("%" + search + "%")

    if category:
        query += " AND category = ?"
        values.append(category)

    sort_options = {
        "price_low": "price ASC",
        "price_high": "price DESC",
        "rating": "overall_rating DESC"
    }

    query += " ORDER BY " + sort_options.get(sort, "product_id DESC")

    products = conn.execute(query, values).fetchall()

    categories = conn.execute(
        "SELECT DISTINCT category FROM products"
    ).fetchall()

    conn.close()

    return render_template(
        "products.html",
        products=products,
        categories=categories,
        search=search,
        selected_category=category,
        selected_sort=sort
    )
@app.route("/product/<int:product_id>")
def product_details(product_id):

    if "customer_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    product = conn.execute(
        "SELECT * FROM products WHERE product_id = ?",
        (product_id,)
    ).fetchone()

    reviews = conn.execute("""
        SELECT reviews.*, customers.name
        FROM reviews
        JOIN customers
        ON reviews.customer_id = customers.customer_id
        WHERE reviews.product_id = ?
        ORDER BY reviews.review_date DESC
    """, (product_id,)).fetchall()

    conn.close()

    if product is None:
        return "Product not found", 404

    return render_template(
        "product_details.html",
        product=product,
        reviews=reviews
    )
def create_reviews_table():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            customer_id INTEGER NOT NULL,
            review_text TEXT NOT NULL,
            rating INTEGER NOT NULL,
            review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)

    conn.commit()
    conn.close()


create_reviews_table()
@app.route("/submit-review/<int:product_id>", methods=["POST"])
def submit_review(product_id):

    if "customer_id" not in session:
        return redirect("/login")

    review_text = request.form.get("review_text", "").strip()

    try:
        rating = int(request.form.get("rating", "0"))
    except ValueError:
        rating = 0

    if not review_text or rating < 1 or rating > 5:
        flash("Please enter a review and select a rating between 1 and 5.")
        return redirect(f"/product/{product_id}")

    conn = sqlite3.connect(DATABASE)

    product = conn.execute(
        "SELECT product_id FROM products WHERE product_id = ?",
        (product_id,)
    ).fetchone()

    if product is None:
        conn.close()
        return "Product not found", 404

    conn.execute("""
        INSERT INTO reviews
        (product_id, customer_id, review_text, rating)
        VALUES (?, ?, ?, ?)
    """, (
        product_id,
        session["customer_id"],
        review_text,
        rating
    ))

    # Calculate the product's average rating
    conn.execute("""
        UPDATE products
        SET overall_rating = (
            SELECT AVG(rating)
            FROM reviews
            WHERE product_id = ?
        )
        WHERE product_id = ?
    """, (product_id, product_id))

    conn.commit()
    conn.close()

    flash("Your review was submitted successfully!")

    return redirect(f"/product/{product_id}")

def create_admins_table():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()
def create_default_admin():

    conn = sqlite3.connect(DATABASE)

    password_hash = generate_password_hash("Admin@123")

    conn.execute("""
        INSERT INTO admins (name, email, password)
        VALUES (?, ?, ?)
        ON CONFLICT(email)
        DO UPDATE SET password = excluded.password
    """, (
        "Administrator",
        "admin@example.com",
        password_hash
    ))

    conn.commit()
    conn.close()


create_default_admin()
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        print("POST REQUEST RECEIVED")
        print("EMAIL:", repr(email))
        print("PASSWORD RECEIVED:", bool(password))

        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row

        admin = conn.execute(
            "SELECT * FROM admins WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        print("ADMIN FOUND:", admin is not None)

        if admin:
            print(
                "PASSWORD MATCH:",
                check_password_hash(admin["password"], password)
            )

        if admin and check_password_hash(admin["password"], password):

            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["name"]

            print("LOGIN SUCCESSFUL")

            return redirect("/admin-dashboard")

        print("LOGIN FAILED")

        flash("Invalid admin email or password!")
        return redirect("/admin-login")

    return render_template("admin_login.html")

@app.route("/admin-dashboard")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_customers = conn.execute(
        "SELECT COUNT(*) FROM customers"
    ).fetchone()[0]

    total_reviews = conn.execute(
        "SELECT COUNT(*) FROM reviews"
    ).fetchone()[0]

    products = conn.execute(
        "SELECT * FROM products"
    ).fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        name=session["admin_name"],
        total_products=total_products,
        total_customers=total_customers,
        total_reviews=total_reviews,
        products=products
    )
@app.route("/add-product", methods=["GET", "POST"])
def add_product():

    # Check admin login
    if "admin_id" not in session:
        return redirect("/admin-login")

    if request.method == "POST":

        product_name = request.form.get("product_name", "").strip()
        category = request.form.get("category", "").strip()

        try:
            price = float(request.form.get("price", "0"))
        except ValueError:
            flash("Please enter a valid price!")
            return redirect("/add-product")

        # Get uploaded image
        image = request.files.get("image")

        # Validate product details
        if not product_name or not category or price <= 0:
            flash("Please enter valid product details!")
            return redirect("/add-product")

        # Check image selection
        if not image or image.filename == "":
            flash("Please select a product image!")
            return redirect("/add-product")

        # Check image extension
        if not allowed_image(image.filename):
            flash("Only JPG, JPEG, PNG and WEBP images are allowed!")
            return redirect("/add-product")

        # Generate a unique image filename
        extension = os.path.splitext(image.filename)[1].lower()
        image_filename = uuid.uuid4().hex + extension

        image_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            image_filename
        )

        try:
            # Save image inside static/uploads
            image.save(image_path)

            # Save product details in database
            with sqlite3.connect(DATABASE) as conn:
                conn.execute("""
                    INSERT INTO products
                    (product_name, category, price, image_filename)
                    VALUES (?, ?, ?, ?)
                """, (
                    product_name,
                    category,
                    price,
                    image_filename
                ))

            flash("Product added successfully!")

            return redirect("/admin-dashboard")

        except Exception:
            # Remove uploaded image if database insertion fails
            if os.path.exists(image_path):
                os.remove(image_path)

            flash("Unable to add product. Please try again!")
            return redirect("/add-product")

    return render_template("add_product.html")
@app.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    product = conn.execute(
        "SELECT * FROM products WHERE product_id = ?",
        (product_id,)
    ).fetchone()

    if product is None:
        conn.close()
        return "Product not found", 404

    if request.method == "POST":

        product_name = request.form.get("product_name", "").strip()
        category = request.form.get("category", "").strip()

        try:
            price = float(request.form.get("price", "0"))
        except ValueError:
            conn.close()
            flash("Invalid price!")
            return redirect(f"/edit-product/{product_id}")

        if not product_name or not category or price <= 0:
            conn.close()
            flash("Please enter valid product details!")
            return redirect(f"/edit-product/{product_id}")

        # Keep the existing image by default
        image_filename = product["image_filename"]
        new_image_path = None

        # Check whether a new image was selected
        image = request.files.get("image")

        if image and image.filename:

            if not allowed_image(image.filename):
                conn.close()
                flash("Only JPG, JPEG, PNG and WEBP images are allowed!")
                return redirect(f"/edit-product/{product_id}")

            # Generate a unique filename
            extension = os.path.splitext(
                secure_filename(image.filename)
            )[1].lower()

            image_filename = uuid.uuid4().hex + extension

            new_image_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                image_filename
            )

            try:
                image.save(new_image_path)

            except Exception:
                conn.close()
                flash("Unable to upload the new image!")
                return redirect(f"/edit-product/{product_id}")

        try:
            conn.execute("""
                UPDATE products
                SET product_name = ?,
                    category = ?,
                    price = ?,
                    image_filename = ?
                WHERE product_id = ?
            """, (
                product_name,
                category,
                price,
                image_filename,
                product_id
            ))

            conn.commit()
            conn.close()

            # Delete old image after successful update
            old_image = product["image_filename"]

            if new_image_path and old_image:
                old_image_path = os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    old_image
                )

                if os.path.exists(old_image_path):
                    os.remove(old_image_path)

            flash("Product updated successfully!")
            return redirect("/admin-dashboard")

        except Exception:
            conn.close()

            # Remove new image if database update fails
            if new_image_path and os.path.exists(new_image_path):
                os.remove(new_image_path)

            flash("Unable to update product!")
            return redirect(f"/edit-product/{product_id}")

    conn.close()

    return render_template(
        "edit_product.html",
        product=product
    )
@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):

    # Check admin login
    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)

    # Check whether product exists
    product = conn.execute(
        "SELECT product_id FROM products WHERE product_id = ?",
        (product_id,)
    ).fetchone()

    if product is None:
        conn.close()
        flash("Product not found!")
        return redirect("/admin-dashboard")

    # Delete associated reviews first
    conn.execute(
        "DELETE FROM reviews WHERE product_id = ?",
        (product_id,)
    )

    # Delete product
    conn.execute(
        "DELETE FROM products WHERE product_id = ?",
        (product_id,)
    )

    conn.commit()
    conn.close()

    flash("Product deleted successfully!")

    return redirect("/admin-dashboard")
@app.route("/manage-customers")
def manage_customers():

    # Check admin login
    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    customers = conn.execute("""
        SELECT customer_id, name, email, phone
        FROM customers
        ORDER BY customer_id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "manage_customers.html",
        customers=customers
    )
@app.route("/manage-reviews")
def manage_reviews():

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    reviews = conn.execute("""
        SELECT
            reviews.review_id,
            reviews.review_text,
            reviews.rating,
            reviews.review_date,
            products.product_name,
            customers.name AS customer_name
        FROM reviews
        JOIN products
            ON reviews.product_id = products.product_id
        JOIN customers
            ON reviews.customer_id = customers.customer_id
        ORDER BY reviews.review_id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "manage_reviews.html",
        reviews=reviews
    )
@app.route("/delete-review/<int:review_id>", methods=["POST"])
def delete_review(review_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)

    review = conn.execute(
        "SELECT product_id FROM reviews WHERE review_id = ?",
        (review_id,)
    ).fetchone()

    if review:
        product_id = review[0]

        conn.execute(
            "DELETE FROM reviews WHERE review_id = ?",
            (review_id,)
        )

        # Recalculate the product's average rating
        conn.execute("""
            UPDATE products
            SET overall_rating = COALESCE(
                (SELECT AVG(rating)
                 FROM reviews
                 WHERE product_id = ?), 0
            )
            WHERE product_id = ?
        """, (product_id, product_id))

        conn.commit()

    conn.close()

    flash("Review deleted successfully!", "success")
    return redirect("/manage-reviews")
@app.route("/delete-customer/<int:customer_id>", methods=["POST"])
def delete_customer(customer_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)

    # Check whether customer exists
    customer = conn.execute(
        "SELECT customer_id FROM customers WHERE customer_id = ?",
        (customer_id,)
    ).fetchone()

    if customer:
        # Delete customer's reviews first
        conn.execute(
            "DELETE FROM reviews WHERE customer_id = ?",
            (customer_id,)
        )

        # Delete customer
        conn.execute(
            "DELETE FROM customers WHERE customer_id = ?",
            (customer_id,)
        )

        # Recalculate product ratings
        conn.execute("""
            UPDATE products
            SET overall_rating = COALESCE(
                (SELECT AVG(rating)
                 FROM reviews
                 WHERE reviews.product_id = products.product_id), 0
            )
        """)

        conn.commit()
        flash("Customer deleted successfully!", "success")

    else:
        flash("Customer not found!", "error")

    conn.close()

    return redirect("/manage-customers")@app.route("/delete-customer/<int:customer_id>", methods=["POST"])
def delete_customer(customer_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)

    # Check whether customer exists
    customer = conn.execute(
        "SELECT customer_id FROM customers WHERE customer_id = ?",
        (customer_id,)
    ).fetchone()

    if customer:
        # Delete customer's reviews first
        conn.execute(
            "DELETE FROM reviews WHERE customer_id = ?",
            (customer_id,)
        )

        # Delete customer
        conn.execute(
            "DELETE FROM customers WHERE customer_id = ?",
            (customer_id,)
        )

        # Recalculate product ratings
        conn.execute("""
            UPDATE products
            SET overall_rating = COALESCE(
                (SELECT AVG(rating)
                 FROM reviews
                 WHERE reviews.product_id = products.product_id), 0
            )
        """)

        conn.commit()
        flash("Customer deleted successfully!", "success")

    else:
        flash("Customer not found!", "error")

    conn.close()

    return redirect("/manage-customers")
@app.route("/reports")
def reports():

    if "admin_id" not in session:
        return redirect("/admin-login")

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    total_customers = conn.execute(
        "SELECT COUNT(*) FROM customers"
    ).fetchone()[0]

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_reviews = conn.execute(
        "SELECT COUNT(*) FROM reviews"
    ).fetchone()[0]

    average_rating = conn.execute(
        "SELECT COALESCE(AVG(rating), 0) FROM reviews"
    ).fetchone()[0]

    products = conn.execute("""
        SELECT
            products.product_id,
            products.product_name,
            products.category,
            COALESCE(AVG(reviews.rating), 0) AS average_rating,
            COUNT(reviews.review_id) AS total_reviews
        FROM products
        LEFT JOIN reviews
            ON products.product_id = reviews.product_id
        GROUP BY products.product_id
        ORDER BY average_rating DESC
    """).fetchall()

    conn.close()

    return render_template(
        "reports.html",
        total_customers=total_customers,
        total_products=total_products,
        total_reviews=total_reviews,
        average_rating=round(average_rating, 2),
        products=products
    )
if __name__ == "__main__":
    app.run(debug=True,port=5001)
