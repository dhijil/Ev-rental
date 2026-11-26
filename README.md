# EV Rental Management System

A **Python** and **PostgreSQL** rental management application supporting **Customer**, **Seller**, and **Admin** workflows with role-based access, `bcrypt` password hashing, and email OTP verification.

---

## Key Features

- **Unified Entry Point (`main1.py`):** Central menu routing users to Customer, Seller, and Admin consoles.
- **Customer Workflow (`userdupe.py`):** Registration with OTP email verification, authentication, electric vehicle browsing, and booking management.
- **Seller Workflow (`sellerdupe.py`):** Seller verification, vehicle listing management, and rental handling.
- **Admin Console (`admindupe1.py`):** Administrative monitoring and structured tabular reporting across platform records.
- **Relational Persistence & Security:** Backed by **PostgreSQL** via `psycopg2`, password hashing with `bcrypt`, and formatted CLI tables using `tabulate`.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3 |
| **Database** | PostgreSQL (`psycopg2`) |
| **Libraries** | `bcrypt`, `tabulate`, `smtplib` |

---

## Project Structure

```text
Ev-rental/
├── main1.py          # Unified CLI launcher
├── userdupe.py       # Customer registration, OTP & booking logic
├── sellerdupe.py     # Seller fleet & booking logic
├── admindupe1.py     # Admin management console
└── README.md
```

---

## Setup & Usage

1. **Clone the repository**
   ```bash
   git clone https://github.com/dhijil/Ev-rental.git
   cd Ev-rental
   ```

2. **Install dependencies**
   ```bash
   pip install psycopg2-binary bcrypt tabulate
   ```

3. **Run the application**
   ```bash
   python main1.py
   ```
