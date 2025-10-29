# File: sellerdupe.py
import random
import re
import smtplib
import bcrypt
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import sys
import os
from tabulate import tabulate
import psycopg2
from psycopg2.extras import RealDictCursor

# ========== CONFIGURATION ==========
EMAIL_SENDER = os.environ.get('EV_EMAIL_SENDER', "evrental13@gmail.com")
EMAIL_PASSWORD = os.environ.get('EV_EMAIL_PASSWORD', "fchr uuif hagy sciu")  # Use env in production

# ========== POSTGRES CONNECTION ==========
def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        password="root",
        port=5433
    )

# ========== HELPERS ==========
def print_header():
    print("=" * 60)
    print("            SELLER SECTION            ")
    print("=" * 60)

def get_hidden_password(prompt):
    print(prompt, end='', flush=True)
    password = ""
    try:
        if sys.platform == "win32":
            import msvcrt
            while True:
                char = msvcrt.getch()
                if char in {b'\r', b'\n'}:
                    print()
                    break
                elif char == b'\x08':  # Backspace
                    if len(password) > 0:
                        password = password[:-1]
                        print('\b \b', end='', flush=True)
                else:
                    password += char.decode('utf-8')
                    print('*', end='', flush=True)
        else:
            import tty, termios
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                while True:
                    char = sys.stdin.read(1)
                    if char in {'\r', '\n'}:
                        print()
                        break
                    elif char == '\x7f' or char == '\b':  # Backspace
                        if len(password) > 0:
                            password = password[:-1]
                            print('\b \b', end='', flush=True)
                    else:
                        password += char
                        print('*', end='', flush=True)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    except Exception:
        password = input("\n(Password: Not hidden for this platform): ")
    return password

def check_email_format(email):
    email = email.strip()
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def get_secure_password():
    while True:
        password = get_hidden_password("Enter password (minimum 7 characters): ")
        if len(password) < 7:
            print("Password must be at least 7 characters long.")
            continue
        re_password = get_hidden_password("Enter password again: ")
        if password != re_password:
            print("Passwords do not match. Please try again.")
            continue
        hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        return hashed_pw.decode('utf-8')

def generate_otp():
    return str(random.randint(100000, 999999))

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
        print(f"Email sent successfully to {user_email}")
        server.quit()
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False

def send_otp_email(email, otp):
    subject = "EV Rental System - Seller OTP Verification"
    body = f"""
Dear Seller,

Your OTP for EV Rental System registration is: {otp}

This OTP is valid for 5 minutes. Please do not share it with anyone.

Best regards,
EV Rental System Team
"""
    return send_email(email, subject, body)

def verify_otp(email, generated_otp, expiry_time):
    print(f"\nOTP has been sent to {email}")
    print("Please check your email and enter the 6-digit OTP.")
    attempts = 3
    while attempts > 0:
        if time.time() > expiry_time:
            print("OTP expired. Please request a new one.")
            return False
        entered_otp = input(f"Enter OTP (Attempts remaining: {attempts}): ").strip()
        if entered_otp == generated_otp:
            print("✅ OTP verified successfully!")
            return True
        else:
            attempts -= 1
            if attempts > 0:
                print(f"Invalid OTP. {attempts} attempts remaining.")
            else:
                print("❌ Maximum attempts exceeded. Please try again later.")
    return False

def check_phone_number(phone_input):
    phone_input = phone_input.strip()
    if not (phone_input.isdigit() and len(phone_input) == 10 and phone_input[0] not in "01"):
        return False, "Phone number must be 10 digits and not start with 0 or 1"
    return True, "Valid phone number"

# ========== SELLER FUNCTIONS ==========
def register_seller():
    print("\n--- Seller Registration ---")
    email = input("Enter email: ").strip()
    if not check_email_format(email):
        print("Invalid email format. Please enter a valid email like: seller@example.com")
        return False
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id FROM seller WHERE email = %s", (email.lower(),))
    if cur.fetchone():
        print("❌ Email already exists. Please use a different email.")
        cur.close()
        conn.close()
        return False
    
    name = input("Enter your full name: ").strip()
    if not name:
        print("Name cannot be empty.")
        cur.close()
        conn.close()
        return False
    
    phone = input("Enter your phone number: ").strip()
    valid, msg = check_phone_number(phone)
    if not valid:
        print(f"❌ {msg}")
        cur.close()
        conn.close()
        return False
    
    password = get_secure_password()
    
    # ✅ OTP verification
    otp = generate_otp()
    expiry_time = time.time() + 300  # 5 minutes
    print("\nSending OTP to your email...")
    if not send_otp_email(email, otp):
        print("❌ Failed to send OTP. Please try again later.")
        cur.close()
        conn.close()
        return False
    
    if not verify_otp(email, otp, expiry_time):
        cur.close()
        conn.close()
        return False
    
    try:
        cur.execute(
            "INSERT INTO seller (email, name, phone, password) VALUES (%s, %s, %s, %s)",
            (email.lower(), name, phone, password)
        )
        conn.commit()
        print("\n✅ Seller registered successfully!")
        print("You can now sign in to access the seller dashboard.")
        cur.close()
        conn.close()
        return True
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        print("❌ Email already exists in system.")
        cur.close()
        conn.close()
        return False

def login_seller():
    """
    Returns the string form of the seller's id if login successful,
    otherwise returns None.
    """
    print("\n--- Seller Login ---")
    email = input("Enter email: ").strip()
    password = get_hidden_password("Enter password: ")
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM seller WHERE email = %s", (email.lower(),))
    seller = cur.fetchone()
    cur.close()
    conn.close()
    
    if not seller:
        print("❌ Invalid email or password.")
        return None
    
    if not bcrypt.checkpw(password.encode('utf-8'), seller["password"].encode('utf-8')):
        print("❌ Invalid email or password.")
        return None
    
    print(f"\n✅ Welcome back, {seller['name']}!")
    return str(seller["id"])

# ========== SELLER FEATURES ==========
def view_bookings(logged_in_seller_id):
    try:
        seller_id = int(logged_in_seller_id)
    except Exception:
        print("❌ Invalid seller id.")
        return
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT id FROM vehicles WHERE added_by = %s", (seller_id,))
    vehicles = cur.fetchall()
    
    if not vehicles:
        print("No vehicles added yet.")
        cur.close()
        conn.close()
        return
    
    vehicle_ids = [v["id"] for v in vehicles]
    cur.execute("SELECT * FROM bookings WHERE vehicle_id = ANY(%s)", (vehicle_ids,))
    bookings = cur.fetchall()
    
    if not bookings:
        print("No bookings for your vehicles.")
        cur.close()
        conn.close()
        return
    
    table = []
    for i, b in enumerate(bookings, 1):
        cur.execute("SELECT model FROM vehicles WHERE id = %s", (b["vehicle_id"],))
        vehicle = cur.fetchone()
        model = vehicle.get("model", "Unknown") if vehicle else "Unknown"
        start = b.get("start_date")
        end = b.get("end_date")
        start_fmt = str(start)[:16] if start else "-"
        end_fmt = str(end)[:16] if end else "-"
        table.append([i, model, start_fmt, end_fmt, f"Rs.{b.get('bill',0)}", b.get("status","")])
    
    print(tabulate(table, headers=["No","Vehicle","From","To","Bill","Status"], tablefmt="grid"))
    cur.close()
    conn.close()

def update_seller(logged_in_seller_id):
    try:
        seller_id = int(logged_in_seller_id)
    except Exception:
        print("Invalid seller id.")
        return
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM seller WHERE id = %s", (seller_id,))
    seller = cur.fetchone()
    
    if not seller:
        print("Seller not found.")
        cur.close()
        conn.close()
        return
    
    print(f"\nCurrent Email: {seller.get('email')}")
    print(f"Current Phone: {seller.get('phone')}")
    
    new_email = input("Enter new email (leave blank to keep current): ").strip().lower()
    if new_email and not check_email_format(new_email):
        print("Invalid email format.")
        cur.close()
        conn.close()
        return
    
    new_phone = input("Enter new phone (10 digits, leave blank to keep current): ").strip()
    if new_phone and not check_phone_number(new_phone):
        print("Invalid phone number.")
        cur.close()
        conn.close()
        return
    
    updates = []
    params = []
    if new_email:
        updates.append("email = %s")
        params.append(new_email)
    if new_phone:
        updates.append("phone = %s")
        params.append(new_phone)
    
    if not updates:
        print("No changes made.")
        cur.close()
        conn.close()
        return
    
    try:
        params.append(seller_id)
        cur.execute(f"UPDATE seller SET {', '.join(updates)} WHERE id = %s", params)
        conn.commit()
        print("✅ Seller details updated successfully!")
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        print("❌ That email is already taken.")
    except Exception as e:
        conn.rollback()
        print(f"❌ Update failed: {e}")
    finally:
        cur.close()
        conn.close()

def add_vehicle(logged_in_seller_id):
    try:
        seller_id = int(logged_in_seller_id)
    except Exception:
        print("Invalid seller id.")
        return
    
    print("\n--- Add New Vehicle ---")
    model = input("Enter vehicle model: ").strip()
    try:
        year = int(input("Enter year: ").strip())
    except ValueError:
        print("Invalid year.")
        return
    
    reg_no = input("Enter registration number: ").strip().upper()
    try:
        price = float(input("Enter price per day: ").strip())
    except ValueError:
        print("Invalid price.")
        return
    
    place = input("Enter place: ").strip()
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        cur.execute(
            """
            INSERT INTO vehicles (model, year, registration_number, price_per_day, place, added_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (model, year, reg_no, price, place, seller_id)
        )
        conn.commit()
        print("✅ Vehicle added successfully!")
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        print("A vehicle with that registration number already exists.")
    except Exception as e:
        conn.rollback()
        print(f"Failed to add vehicle: {e}")
    finally:
        cur.close()
        conn.close()

def view_my_vehicles(logged_in_seller_id):
    try:
        seller_id = int(logged_in_seller_id)
    except Exception:
        print("Invalid seller id.")
        return
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM vehicles WHERE added_by = %s", (seller_id,))
    vehicles = cur.fetchall()
    cur.close()
    conn.close()
    
    if not vehicles:
        print("No vehicles added yet.")
        return
    
    table = [[i+1, v.get("model"), v.get("registration_number"), v.get("place"), f"Rs.{v.get('price_per_day')}"] for i,v in enumerate(vehicles)]
    print(tabulate(table, headers=["No","Model","Reg No","Place","Price/Day"], tablefmt="grid"))
    return vehicles

def delete_vehicle(logged_in_seller_id):
    vehicles = view_my_vehicles(logged_in_seller_id)
    if not vehicles:
        return
    
    try:
        choice = int(input("Enter vehicle number to delete: "))
        if choice < 1 or choice > len(vehicles):
            print("Invalid choice.")
            return
    except:
        print("Invalid input.")
        return
    
    vehicle_id = vehicles[choice-1].get("id")
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM vehicles WHERE id = %s", (vehicle_id,))
        conn.commit()
        print("✅ Vehicle deleted successfully!")
    except Exception as e:
        conn.rollback()
        print(f"Failed to delete vehicle: {e}")
    finally:
        cur.close()
        conn.close()

# ========== MENU ==========
def seller_menu(seller_id=None):
    """
    seller_id optional:
    - if provided (string), opens menu for that logged-in seller
    - if not provided, prompts seller to login (or register) first, then opens menu
    This keeps backwards compatibility with callers that call seller_menu() without args.
    """
    # If no seller_id provided, require login/register first
    if seller_id is None:
        while True:
            print("\n--- Seller Access ---")
            print("1. Register")
            print("2. Login")
            print("3. Back")
            ch = input("Choose: ").strip()
            if ch == "1":
                register_seller()
            elif ch == "2":
                sid = login_seller()
                if sid:
                    seller_id = sid
                    break
            elif ch == "3":
                return
            else:
                print("Invalid choice.")
    
    # At this point seller_id is set (string)
    while True:
        print("\n==== Seller Menu ====")
        print("1. View Bookings (for your vehicles)")
        print("2. Update Your Email/Phone")
        print("3. Add New Vehicle")
        print("4. View All Your Vehicles")
        print("5. Delete Vehicle")
        print("6. Logout")
        ch = input("Choose: ").strip()
        if ch == "1": view_bookings(seller_id)
        elif ch == "2": update_seller(seller_id)
        elif ch == "3": add_vehicle(seller_id)
        elif ch == "4": view_my_vehicles(seller_id)
        elif ch == "5": delete_vehicle(seller_id)
        elif ch == "6":
            break
        else: print("Invalid choice.")

# ========== MAIN ==========
def main1():
    while True:
        print("\n--- Seller Section ---")
        print("1. sign up")
        print("2. sign in")
        print("3. Exit")
        ch = input("Choose: ").strip()
        if ch == "1": register_seller()
        elif ch == "2":
            seller_id = login_seller()
            if seller_id:
                seller_menu(seller_id)
        elif ch == "3": break
        else: print("Invalid choice.")

if __name__ == "__main__":
    main1()
