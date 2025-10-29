# File: userdupe.py
import random
import time
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
import os
from tabulate import tabulate
import psycopg2
from psycopg2.extras import RealDictCursor

# ========== CONFIGURATION ==========
EMAIL_SENDER = os.environ.get('EV_EMAIL_SENDER', "evrental13@gmail.com")
EMAIL_PASSWORD = os.environ.get('EV_EMAIL_PASSWORD', "fchr uuif hagy sciu")

# ========== POSTGRES CONNECTION ==========
def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        password="root",
        port=5433
    )

# ========== GLOBAL ==========
current_user = None

# ========== EMAIL HELPERS ==========
def send_email(user_email, subject, body):
    msg = MIMEMultipart()
    msg['From'] = EMAIL_SENDER
    msg['To'] = user_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.sendmail(EMAIL_SENDER, user_email, msg.as_string())
        server.quit()
        print(f" Email sent to {user_email}")
        return True
    except Exception as e:
        print(f" Email failed: {e}")
        return False

def generate_otp():
    return str(random.randint(100000, 999999))

def send_otp(email):
    otp = generate_otp()
    subject = "EV Rental System - OTP Verification"
    body = f"Your OTP is {otp}. Valid for 5 minutes."
    if send_email(email, subject, body):
        return otp
    else:
        # fallback for testing
        print(f"⚡ OTP for {email}: {otp}")
        return otp

# ========== USER MODULE FUNCTIONS ==========
def register_user():
    print("\n--- User Registration ---")
    email = input("Enter email: ").strip().lower()
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id FROM users WHERE email = %s", (email,))
    if cur.fetchone():
        print("❌ Email already registered.")
        cur.close()
        conn.close()
        return False
    
    name = input("Enter your full name: ").strip()
    if not name:
        print("❌ Name cannot be empty.")
        cur.close()
        conn.close()
        return False
    
    phone = input("Enter your phone number (10 digits): ").strip()
    if not (phone.isdigit() and len(phone) == 10 and phone[0] not in "01"):
        print("❌ Invalid phone number. Must be 10 digits and not start with 0 or 1.")
        cur.close()
        conn.close()
        return False
    
    password = input("Create password: ").strip()
    if len(password) < 7:
        print("❌ Password must be at least 7 characters long.")
        cur.close()
        conn.close()
        return False
    
    # Send OTP
    otp = send_otp(email)
    if not otp:
        cur.close()
        conn.close()
        return False
    
    expiry = time.time() + 300  # 5 minutes
    entered = input("Enter OTP sent to your email: ").strip()
    if entered == otp and time.time() < expiry:
        cur.execute(
            "INSERT INTO users (email, name, phone, password) VALUES (%s, %s, %s, %s)",
            (email, name, phone, password)
        )
        conn.commit()
        print("✅ Registration successful!")
        cur.close()
        conn.close()
        return True
    
    print("❌ OTP invalid or expired.")
    cur.close()
    conn.close()
    return False

def login_user():
    global current_user
    print("\n--- User Login ---")
    email = input("Enter email: ").strip().lower()
    password = input("Enter password: ").strip()
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
    user = cur.fetchone()
    cur.close()
    conn.close()
    
    if not user:
        print("❌ Invalid email or password.")
        return False
    
    current_user = user
    print(f"✅ Welcome {current_user['email']}!")
    return True

# ========== VEHICLE SEARCH ==========
def search_vehicles_by_place():
    place_input = input("Enter place to search: ").strip()
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM vehicles WHERE place ILIKE %s", (f"%{place_input}%",))
    vehicles = cur.fetchall()
    cur.close()
    conn.close()
    
    if not vehicles:
        print("⚠️ No vehicles found.")
        return []
    
    table = [[i+1, v.get("model",""), v.get("registration_number",""), v.get("place",""), f"Rs.{v.get('price_per_day','')}"] for i,v in enumerate(vehicles)]
    print(tabulate(table, headers=["No","Model","Reg No","Place","Price/Day"], tablefmt="grid"))
    return vehicles

# ========== DATE/TIME HELPERS ==========
def parse_date(date_str):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except:
            continue
    return None

def parse_time(time_str):
    try:
        return datetime.strptime(time_str, "%H:%M").time()
    except:
        return None

# ========== BOOKING ==========
def book_vehicle():
    global current_user
    if current_user is None:
        print("⚠️ Login required.")
        return
    
    vehicles = search_vehicles_by_place()
    if not vehicles:
        return
    
    try:
        choice = int(input("Select vehicle number: "))
        if choice < 1 or choice > len(vehicles):
            print("❌ Invalid choice.")
            return
    except:
        print("❌ Invalid input.")
        return
    
    vehicle = vehicles[choice-1]
    place = vehicle.get("place","")
    
    # Flexible date inputs
    start_date_str = input("Enter start date (YYYY-MM-DD or DD-MM-YYYY): ").strip()
    end_date_str = input("Enter end date (YYYY-MM-DD or DD-MM-YYYY): ").strip()
    start_date = parse_date(start_date_str)
    end_date = parse_date(end_date_str)
    
    if not start_date or not end_date:
        print("❌ Invalid date format.")
        return
    
    if end_date < start_date:
        print("❌ End date must be after start date.")
        return
    
    # Time inputs
    start_time_str = input("Enter start time (HH:MM) min 24hr: ").strip()
    end_time_str = input("Enter end time (HH:MM) min 24hr: ").strip()
    start_time = parse_time(start_time_str)
    end_time = parse_time(end_time_str)
    
    if not start_time or not end_time:
        print("❌ Invalid time format. Use HH:MM (24hr).")
        return
    
    # Combine into datetime
    start_dt = datetime.combine(start_date.date(), start_time)
    end_dt = datetime.combine(end_date.date(), end_time)
    
    if end_dt <= start_dt:
        print("❌ End datetime must be after start datetime.")
        return
    
    # Prevent double booking
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        """
        SELECT id FROM bookings 
        WHERE vehicle_id = %s AND status = 'booked' 
        AND (start_date, end_date) OVERLAPS (%s, %s)
        """,
        (vehicle["id"], start_dt, end_dt)
    )
    existing = cur.fetchone()
    
    if existing:
        print("⚠️ This vehicle is already booked for the selected dates/times.")
        cur.close()
        conn.close()
        return
    
    # ====== BILLING LOGIC ======
    from math import floor
    # Total duration in hours
    duration_hours = (end_dt - start_dt).total_seconds() / 3600
    amount_per_day = int(vehicle.get("price_per_day", 0))
    hourly_rate = amount_per_day / 24  # per-hour fee
    full_days = floor(duration_hours / 24)
    extra_hours = duration_hours - (full_days * 24)
    
    if extra_hours >= 24:
        # Extra hours >= 24, count as extra full day
        total_days = full_days + 1
        bill = total_days * amount_per_day
    else:
        # Charge full days + per-hour fee
        bill = (full_days * amount_per_day) + (extra_hours * hourly_rate)
    
    bill = round(bill, 2)
    
    # ====== SAVE BOOKING ======
    cur.execute(
        """
        INSERT INTO bookings (user_id, vehicle_id, place, amount, start_date, end_date, start_time, end_time, bill, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (current_user["id"], vehicle["id"], place, amount_per_day, start_dt, end_dt, start_time_str, end_time_str, bill, "booked")
    )
    conn.commit()
    cur.close()
    conn.close()
    
    print(f"✅ Vehicle booked from {start_dt} to {end_dt}. Bill: Rs.{bill}")

def view_my_bookings():
    global current_user
    if current_user is None:
        print("⚠️ Login required.")
        return
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM bookings WHERE user_id = %s", (current_user["id"],))
    bookings = cur.fetchall()
    
    if not bookings:
        print("ℹ️ No bookings found.")
        cur.close()
        conn.close()
        return
    
    table = []
    for i,b in enumerate(bookings,1):
        cur.execute("SELECT model FROM vehicles WHERE id = %s", (b["vehicle_id"],))
        vehicle = cur.fetchone()
        model = vehicle.get("model","Unknown") if vehicle else "Unknown"
        start = b.get("start_date")
        end = b.get("end_date")
        start_fmt = start.strftime("%d-%m-%Y %H:%M") if isinstance(start, datetime) else str(start)
        end_fmt = end.strftime("%d-%m-%Y %H:%M") if isinstance(end, datetime) else str(end)
        table.append([i, model, start_fmt, end_fmt, f"Rs.{b.get('bill',0)}", b.get("status","")])
    
    print(tabulate(table, headers=["No","Vehicle","From","To","Bill","Status"], tablefmt="grid"))
    cur.close()
    conn.close()

def cancel_booking():
    global current_user
    if current_user is None:
        print("⚠️ Login required.")
        return
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM bookings WHERE user_id = %s AND status = 'booked'", (current_user["id"],))
    bookings = cur.fetchall()
    
    if not bookings:
        print("ℹ️ No active bookings to cancel.")
        cur.close()
        conn.close()
        return
    
    # Display bookings
    table = []
    for i, b in enumerate(bookings, 1):
        cur.execute("SELECT model FROM vehicles WHERE id = %s", (b["vehicle_id"],))
        vehicle = cur.fetchone()
        model = vehicle.get("model","Unknown") if vehicle else "Unknown"
        start = b.get("start_date")
        start_fmt = start.strftime("%d-%m-%Y %H:%M") if isinstance(start, datetime) else str(start)
        table.append([i, model, start_fmt, f"Rs.{b.get('bill',0)}", b.get("status","")])
    
    print(tabulate(table, headers=["No","Vehicle","From","Bill","Status"], tablefmt="grid"))
    
    # Ask user which booking to cancel
    try:
        choice = int(input("Enter booking number to cancel: ").strip())
        if choice < 1 or choice > len(bookings):
            print("❌ Invalid choice.")
            cur.close()
            conn.close()
            return
    except:
        print("❌ Invalid input.")
        cur.close()
        conn.close()
        return
    
    booking = bookings[choice-1]
    cur.execute("UPDATE bookings SET status = 'cancelled' WHERE id = %s", (booking["id"],))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Booking cancelled successfully.")

# ========== USER MENU ==========
def user_menu():
    while True:
        print("\n==== User Menu ====")
        print("1. sign up")
        print("2. sign in")
        print("3. Search Vehicle")
        print("4. Book Vehicle")
        print("5. View My Bookings")
        print("6. Cancel Booking")
        print("7. Exit")
        ch = input("Choose: ").strip()
        if ch=="1": register_user()
        elif ch=="2": login_user()
        elif ch=="3": search_vehicles_by_place()
        elif ch=="4": book_vehicle()
        elif ch=="5": view_my_bookings()
        elif ch=="6": cancel_booking()
        elif ch=="7": break
        else: print("Invalid choice.")

if __name__ == "__main__":
    user_menu()
