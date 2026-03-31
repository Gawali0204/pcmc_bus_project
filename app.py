from flask import Flask, render_template, request, redirect, session
from db import get_connection
from shortest_path import dijkstra, graph

app = Flask(__name__)
app.secret_key = "pcmc_secret_key"


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    message = ""

    if request.method == "POST":
        name = request.form["name"].strip()
        mobile = request.form["mobile"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()

        if not mobile.isdigit() or len(mobile) != 10:
            message = "Mobile number must be exactly 10 digits."
            return render_template("register.html", message=message)

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, mobile, email, password) VALUES (%s, %s, %s, %s)",
                (name, mobile, email, password)
            )
            conn.commit()
            message = "Registration successful. Please login."
        except Exception:
            message = "Email already exists or some error occurred."
        finally:
            cursor.close()
            conn.close()

    return render_template("register.html", message=message)


@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""

    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"].strip()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s AND password = %s",
            (email, password)
        )
        user = cursor.fetchone()

        cursor.close()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect("/dashboard")
        else:
            message = "Invalid email or password."

    return render_template("login.html", message=message)


@app.route("/admin", methods=["GET", "POST"])
def admin():
    message = ""

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM admins WHERE username = %s AND password = %s",
            (username, password)
        )
        admin_user = cursor.fetchone()

        cursor.close()
        conn.close()

        if admin_user:
            session["admin"] = admin_user["username"]
            return redirect("/admin_dashboard")
        else:
            message = "Invalid admin username or password."

    return render_template("admin_login.html", message=message)


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    return render_template("dashboard.html", name=session["user_name"])


@app.route("/routes")
def routes_page():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM routes")
    routes = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("routes.html", routes=routes)


@app.route("/booking", methods=["GET", "POST"])
def booking():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM routes")
    routes = cursor.fetchall()

    message = ""

    if request.method == "POST":
        passenger_name = request.form["passenger_name"].strip()
        mobile = request.form["mobile"].strip()
        bus_no = request.form["bus_no"].strip()
        source = request.form["source"].strip()
        destination = request.form["destination"].strip()
        seats = request.form["seats"].strip()

        if not mobile.isdigit() or len(mobile) != 10:
            message = "Mobile number must be exactly 10 digits."
            cursor.close()
            conn.close()
            return render_template("booking.html", routes=routes, message=message)

        if not seats.isdigit() or int(seats) <= 0:
            message = "Seats must be a positive number."
            cursor.close()
            conn.close()
            return render_template("booking.html", routes=routes, message=message)

        seats = int(seats)

        cursor.execute(
            "SELECT fare FROM routes WHERE bus_no = %s AND source = %s AND destination = %s",
            (bus_no, source, destination)
        )
        selected_route = cursor.fetchone()

        if not selected_route:
            message = "Selected route is invalid. Please choose correct bus/source/destination."
            cursor.close()
            conn.close()
            return render_template("booking.html", routes=routes, message=message)

        fare = float(selected_route["fare"])
        total_fare = fare * seats

        insert_cursor = conn.cursor()
        insert_cursor.execute("""
            INSERT INTO bookings
            (user_id, passenger_name, mobile, bus_no, source, destination, seats, total_fare)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            session["user_id"],
            passenger_name,
            mobile,
            bus_no,
            source,
            destination,
            seats,
            total_fare
        ))
        conn.commit()

        booking_id = insert_cursor.lastrowid
        insert_cursor.close()

        booking_data = {
            "booking_id": booking_id,
            "passenger_name": passenger_name,
            "mobile": mobile,
            "bus_no": bus_no,
            "source": source,
            "destination": destination,
            "seats": seats,
            "total_fare": total_fare
        }

        cursor.close()
        conn.close()

        return render_template("ticket.html", booking=booking_data)

    cursor.close()
    conn.close()
    return render_template("booking.html", routes=routes, message=message)


@app.route("/map")
def map_page():
    if "user_id" not in session:
        return redirect("/login")

    return render_template("map.html")


@app.route("/shortest_path", methods=["GET", "POST"])
def shortest_path_page():
    if "user_id" not in session:
        return redirect("/login")

    nodes = list(graph.keys())
    result = None

    if request.method == "POST":
        source = request.form["source"]
        destination = request.form["destination"]

        if source == destination:
            result = {
                "source": source,
                "destination": destination,
                "distance": 0,
                "path": source
            }
        else:
            cost, path = dijkstra(graph, source, destination)

            if path:
                result = {
                    "source": source,
                    "destination": destination,
                    "distance": cost,
                    "path": " -> ".join(path)
                }
            else:
                result = {
                    "source": source,
                    "destination": destination,
                    "distance": "No path",
                    "path": "No path found"
                }

    return render_template("shortest_path.html", nodes=nodes, result=result)


@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        return redirect("/admin")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()

    cursor.execute("SELECT * FROM routes")
    routes = cursor.fetchall()

    cursor.execute("SELECT * FROM bookings")
    bookings = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "admin_dashboard.html",
        users=users,
        routes=routes,
        bookings=bookings
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)