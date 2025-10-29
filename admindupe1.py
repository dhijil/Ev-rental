# File: admindupe1.py
#!/usr/bin/env python3
"""
admindupe1.py - Admin Console for EV Rental System
Single-file module. Usage:
  - Run standalone: python admindupe1.py
  - Import into main app:
      from admindupe1 import admin_menu
      admin_menu()
"""

import hashlib
import sys
from datetime import datetime
from tabulate import tabulate
import psycopg2
from psycopg2.extras import RealDictCursor

# ========== POSTGRES CONNECTION ==========
def get_db_connection():
    return psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        password="root",
        port=5433
    )

# --- Helpers ---
def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def pretty_print(docs, entity="Record"):
    """Pretty print a list of documents as table and return {index: id} mapping"""
    if not docs:
        print(f"\n(No {entity}s found)\n")
        return {}
    
    table = []
    index_map = {}
    for i, d in enumerate(docs, start=1):
        index_map[i] = d["id"]
        # hide id and password for security
        printable = {k: str(v) for k, v in d.items() if k not in ["id", "password"]}
        row = [i] + list(printable.values())
        table.append(row)
    
    headers = ["No"] + [k for k in docs[0] if k not in ["id", "password"]]
    print(tabulate(table, headers=headers, tablefmt="grid"))
    return index_map

# --- Ensure Default Admin ---
def ensure_admin_exists():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM admins")
    count = cur.fetchone()[0]
    
    if count == 0:
        username = "dhijil"
        password = "12345678"
        cur.execute(
            "INSERT INTO admins (username, password_hash, created_at) VALUES (%s, %s, %s)",
            (username, sha256_hex(password), datetime.utcnow())
        )
        conn.commit()
        print(f"✅ Default admin created (username={username}, password={password})")
    
    cur.close()
    conn.close()

# --- Admin Auth ---
def authenticate():
    username = input("Admin username: ").strip()
    pw = input("Admin password: ")
    
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM admins WHERE username = %s", (username,))
    user_doc = cur.fetchone()
    cur.close()
    conn.close()
    
    if not user_doc:
        print("❌ Admin user not found.")
        return None
    
    if user_doc.get("password_hash") == sha256_hex(pw):
        return username
    
    print("❌ Invalid password.")
    return None

# --- Seller Management ---
def manage_sellers():
    while True:
        print("\n--- Seller Management ---")
        print("1) View all sellers")
        print("3) Update seller")
        print("4) Delete seller")
        print("5) Back")
        choice = input("Choose: ").strip()
        
        if choice == "1":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM seller")
            docs = cur.fetchall()
            cur.close()
            conn.close()
            pretty_print(docs, "Seller")
        
        elif choice == "3":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM seller")
            docs = cur.fetchall()
            mapping = pretty_print(docs, "Seller")
            try:
                idx = int(input("Enter seller number: ").strip())
                real_id = mapping.get(idx)
                if not real_id:
                    print("Invalid number.")
                    cur.close()
                    conn.close()
                    continue
                
                new_name = input("New name: ").strip()
                new_email = input("New email: ").strip()
                new_phone = input("New phone: ").strip()
                
                updates = []
                params = []
                if new_name:
                    updates.append("name = %s")
                    params.append(new_name)
                if new_email:
                    updates.append("email = %s")
                    params.append(new_email)
                if new_phone:
                    updates.append("phone = %s")
                    params.append(new_phone)
                
                if updates:
                    params.append(real_id)
                    cur.execute(f"UPDATE seller SET {', '.join(updates)} WHERE id = %s", params)
                    conn.commit()
                    print("✅ Seller updated.")
                else:
                    print("No changes provided.")
            except ValueError:
                print("Enter a valid number.")
            finally:
                cur.close()
                conn.close()
        
        elif choice == "4":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM seller")
            docs = cur.fetchall()
            mapping = pretty_print(docs, "Seller")
            try:
                idx = int(input("Enter seller number: ").strip())
                real_id = mapping.get(idx)
                if not real_id:
                    print("Invalid number.")
                    cur.close()
                    conn.close()
                    continue
                
                cur.execute("DELETE FROM seller WHERE id = %s", (real_id,))
                conn.commit()
                print("✅ Seller deleted.")
            except ValueError:
                print("Enter a valid number.")
            finally:
                cur.close()
                conn.close()
        
        elif choice == "5":
            break
        else:
            print("Invalid choice. Please enter 1-5.")

# --- User Management ---
def manage_users():
    while True:
        print("\n--- User Management ---")
        print("1) View all users")
        print("3) Delete user")
        print("4) Back")
        choice = input("Choose: ").strip()
        
        if choice == "1":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM users")
            docs = cur.fetchall()
            cur.close()
            conn.close()
            pretty_print(docs, "User")
        
        elif choice == "3":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM users")
            docs = cur.fetchall()
            mapping = pretty_print(docs, "User")
            try:
                idx = int(input("Enter user number: ").strip())
                real_id = mapping.get(idx)
                if not real_id:
                    print("Invalid number.")
                    cur.close()
                    conn.close()
                    continue
                
                cur.execute("DELETE FROM users WHERE id = %s", (real_id,))
                conn.commit()
                print("✅ User deleted.")
            except ValueError:
                print("Enter a valid number.")
            finally:
                cur.close()
                conn.close()
        
        elif choice == "4":
            break
        else:
            print("Invalid choice. Please enter 1-4.")

def manage_bookings():
    while True:
        print("\n--- Booking Management ---")
        print("1) View all bookings")
        print("2) Cancel / Delete booking")
        print("3) Back")
        choice = input("Choose: ").strip()
        
        if choice == "1":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM bookings")
            docs = cur.fetchall()
            
            if not docs:
                print("\n(No bookings found)\n")
                cur.close()
                conn.close()
                continue
            
            table = []
            index_map = {}
            for i, b in enumerate(docs, start=1):
                index_map[i] = b["id"]
                # Fetch related info
                cur.execute("SELECT model FROM vehicles WHERE id = %s", (b.get("vehicle_id"),))
                vehicle = cur.fetchone()
                cur.execute("SELECT email FROM users WHERE id = %s", (b.get("user_id"),))
                user = cur.fetchone()
                
                model = vehicle.get("model", "Unknown") if vehicle else "Unknown"
                user_email = user.get("email", "Unknown") if user else "Unknown"
                start = b.get("start_date")
                end = b.get("end_date")
                # Format dates
                start_fmt = start.strftime("%d-%m-%Y %H:%M") if isinstance(start, datetime) else str(start)
                end_fmt = end.strftime("%d-%m-%Y %H:%M") if isinstance(end, datetime) else str(end)
                table.append([i, model, user_email, start_fmt, end_fmt, f"Rs.{b.get('bill', 0)}", b.get("status", "")])
            
            headers = ["No", "Vehicle", "User", "From", "To", "Bill", "Status"]
            print(tabulate(table, headers=headers, tablefmt="grid"))
            cur.close()
            conn.close()
        
        elif choice == "2":
            conn = get_db_connection()
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM bookings")
            docs = cur.fetchall()
            
            if not docs:
                print("\n(No bookings found)\n")
                cur.close()
                conn.close()
                continue
            
            mapping = {}
            table = []
            for i, b in enumerate(docs, start=1):
                mapping[i] = b["id"]
                cur.execute("SELECT model FROM vehicles WHERE id = %s", (b.get("vehicle_id"),))
                vehicle = cur.fetchone()
                model = vehicle.get("model", "Unknown") if vehicle else "Unknown"
                table.append([i, model, b.get("status", ""), f"Rs.{b.get('bill', 0)}"])
            
            print(tabulate(table, headers=["No", "Vehicle", "Status", "Bill"], tablefmt="grid"))
            
            try:
                idx = int(input("Enter booking number to cancel/delete: ").strip())
                real_id = mapping.get(idx)
                if not real_id:
                    print("Invalid number.")
                    cur.close()
                    conn.close()
                    continue
                
                action = input("Cancel (c) or Delete (d)? ").strip().lower()
                if action == "c":
                    cur.execute("UPDATE bookings SET status = 'cancelled' WHERE id = %s", (real_id,))
                    conn.commit()
                    print("✅ Booking cancelled.")
                elif action == "d":
                    cur.execute("DELETE FROM bookings WHERE id = %s", (real_id,))
                    conn.commit()
                    print("✅ Booking deleted.")
                else:
                    print("Invalid choice. Use 'c' or 'd'.")
            except ValueError:
                print("Enter a valid number.")
            finally:
                cur.close()
                conn.close()
        
        elif choice == "3":
            break
        else:
            print("Invalid choice. Please enter 1-3.")

# ---- admin_menu now accepts an optional parameter (no other feature changes) ----
def admin_menu(admin_user=None):
    if admin_user is None:
        ensure_admin_exists()
        admin_user = authenticate()
        if not admin_user:
            print("Authentication failed. Returning to caller.")
            return
    
    print(f"\nWelcome, Admin: {admin_user}\n")
    while True:
        print("\n=== ADMIN MENU ===")
        print("1) Manage Sellers")
        print("2) Manage Users")
        print("3) Manage Bookings")  # new option
        print("4) Logout")
        choice = input("Choose: ").strip()
        
        if choice == "1":
            manage_sellers()
        elif choice == "2":
            manage_users()
        elif choice == "3":
            manage_bookings()  # all new booking function
        elif choice == "4":
            print(" Logged out.")
            break
        else:
            print("Invalid option.")

# --- Standalone entrypoint ---
def main():
    ensure_admin_exists()
    admin_user = authenticate()
    if not admin_user:
        print("Authentication failed. Exiting.")
        return
    admin_menu(admin_user)

if __name__ == "__main__":
    main()
