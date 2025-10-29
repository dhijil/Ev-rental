# File: main1.py
# main.py - Unified entry for EV Rental System

import sys
from userdupe import user_menu  # expects a function user_menu() in userdupe.py
from sellerdupe import main1  # seller module's main() is aliased as seller_main
from admindupe1 import admin_menu

def main():
    while True:
        print("=" * 60)
        print("            EV RENTAL SYSTEM MAIN MENU            ")
        print("=" * 60)
        print("1. User")
        print("2. Seller")
        print("3. Admin")
        print("4. Exit")
        choice = input("Enter your choice (1-4): ").strip()
        
        if choice == "1":
            user_menu()
        elif choice == "2":
            main1()
        elif choice == "3":
            admin_menu()
        elif choice == "4":
            print("Exiting... Goodbye!")
            sys.exit(0)
        else:
            print("Invalid choice. Please enter 1-4.")

if __name__ == "__main__":
    main()
