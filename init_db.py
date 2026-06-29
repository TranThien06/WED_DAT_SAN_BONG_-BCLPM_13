import sqlite3
import hashlib
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "football_booking.db")

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("Existing database file removed.")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Enable Foreign Keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Create Tables
    print("Creating tables...")
    
    cursor.execute("""
    CREATE TABLE users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE,
        phone TEXT UNIQUE,
        password_hash TEXT NOT NULL,
        avatar TEXT,
        role TEXT CHECK(role IN ('CUSTOMER','MANAGER','ADMIN','STAFF')) NOT NULL,
        status TEXT CHECK(status IN ('ACTIVE','BLOCKED')) DEFAULT 'ACTIVE',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE locations (
        location_id INTEGER PRIMARY KEY AUTOINCREMENT,
        province TEXT,
        district TEXT,
        ward TEXT
    );
    """)

    cursor.execute("""
    CREATE TABLE stadiums (
        stadium_id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_id INTEGER NOT NULL,
        location_id INTEGER,
        stadium_name TEXT NOT NULL,
        address TEXT,
        description TEXT,
        thumbnail TEXT,
        approval_status TEXT CHECK(approval_status IN ('PENDING','APPROVED','REJECTED')) DEFAULT 'PENDING',
        status TEXT CHECK(status IN ('ACTIVE','MAINTENANCE','INACTIVE')) DEFAULT 'ACTIVE',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (owner_id) REFERENCES users(user_id) ON DELETE CASCADE,
        FOREIGN KEY (location_id) REFERENCES locations(location_id) ON DELETE SET NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE field_types (
        type_id INTEGER PRIMARY KEY AUTOINCREMENT,
        type_name TEXT NOT NULL,
        player_count INTEGER
    );
    """)

    cursor.execute("""
    CREATE TABLE fields (
        field_id INTEGER PRIMARY KEY AUTOINCREMENT,
        stadium_id INTEGER NOT NULL,
        type_id INTEGER NOT NULL,
        field_name TEXT,
        status TEXT CHECK(status IN ('AVAILABLE','MAINTENANCE')) DEFAULT 'AVAILABLE',
        FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id) ON DELETE CASCADE,
        FOREIGN KEY (type_id) REFERENCES field_types(type_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE field_images (
        image_id INTEGER PRIMARY KEY AUTOINCREMENT,
        field_id INTEGER,
        image_url TEXT,
        FOREIGN KEY (field_id) REFERENCES fields(field_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE time_slots (
        slot_id INTEGER PRIMARY KEY AUTOINCREMENT,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL
    );
    """)

    cursor.execute("""
    CREATE TABLE field_prices (
        price_id INTEGER PRIMARY KEY AUTOINCREMENT,
        field_id INTEGER,
        slot_id INTEGER,
        day_type TEXT CHECK(day_type IN ('WEEKDAY','WEEKEND','HOLIDAY')),
        price REAL,
        FOREIGN KEY (field_id) REFERENCES fields(field_id) ON DELETE CASCADE,
        FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE bookings (
        booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        field_id INTEGER NOT NULL,
        booking_date TEXT NOT NULL,
        slot_id INTEGER NOT NULL,
        total_amount REAL,
        deposit_amount REAL,
        status TEXT CHECK(status IN ('PENDING','CONFIRMED','COMPLETED','CANCELLED')) DEFAULT 'PENDING',
        note TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE,
        FOREIGN KEY (field_id) REFERENCES fields(field_id) ON DELETE CASCADE,
        FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE payments (
        payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER NOT NULL,
        amount REAL,
        payment_method TEXT CHECK(payment_method IN ('MOMO','VNPAY','BANKING','CASH')),
        transaction_code TEXT,
        payment_status TEXT CHECK(payment_status IN ('PENDING','SUCCESS','FAILED')),
        paid_at DATETIME,
        FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE services (
        service_id INTEGER PRIMARY KEY AUTOINCREMENT,
        stadium_id INTEGER,
        service_name TEXT,
        price REAL,
        stock_quantity INTEGER,
        status BOOLEAN DEFAULT 1,
        FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE booking_services (
        booking_service_id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_id INTEGER,
        service_id INTEGER,
        quantity INTEGER,
        unit_price REAL,
        FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE,
        FOREIGN KEY (service_id) REFERENCES services(service_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        stadium_id INTEGER,
        rating INTEGER CHECK (rating BETWEEN 1 AND 5),
        comment TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE,
        FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE employees (
        employee_id INTEGER PRIMARY KEY AUTOINCREMENT,
        stadium_id INTEGER,
        user_id INTEGER,
        position TEXT,
        FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE find_match_posts (
        post_id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        field_id INTEGER,
        match_date TEXT,
        slot_id INTEGER,
        team_name TEXT,
        required_players INTEGER,
        content TEXT,
        status TEXT CHECK(status IN ('OPEN','CLOSED')) DEFAULT 'OPEN',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE,
        FOREIGN KEY (field_id) REFERENCES fields(field_id) ON DELETE CASCADE,
        FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
    );
    """)

    # 2. Insert Seed Data
    print("Seeding database...")
    
    # Users
    users_data = [
        ("Quản Trị Viên", "admin@gmail.com", "0999999999", hash_password("123456"), "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80", "ADMIN"),
        ("Chủ Sân Bóng Nguyễn Văn B", "manager@gmail.com", "0988888888", hash_password("123456"), "https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?auto=format&fit=crop&w=150&q=80", "MANAGER"),
        ("Khách Hàng Trần Văn C", "customer@gmail.com", "0977777777", hash_password("123456"), "https://images.unsplash.com/photo-1527980965255-d3b416303d12?auto=format&fit=crop&w=150&q=80", "CUSTOMER"),
        ("Nhân Viên Trực Sân", "staff@gmail.com", "0966666666", hash_password("123456"), "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=150&q=80", "STAFF")
    ]
    cursor.executemany("INSERT INTO users (full_name, email, phone, password_hash, avatar, role) VALUES (?, ?, ?, ?, ?, ?)", users_data)

    # Locations (Starts empty, will be auto-created as Managers add stadiums)
    locations_data = []

    # Stadiums (Starts empty)
    stadiums_data = []

    # Field Types (Required meta data)
    field_types_data = [
        ("Sân 5 người", 5),
        ("Sân 7 người", 7),
        ("Sân 11 người", 11)
    ]
    cursor.executemany("INSERT INTO field_types (type_name, player_count) VALUES (?, ?)", field_types_data)

    # Fields (Starts empty, added by Manager)
    fields_data = []

    # Time Slots (Required meta data)
    time_slots_data = [
        ("06:00", "07:30"),
        ("08:00", "09:30"),
        ("15:30", "17:00"),
        ("17:30", "19:00"),
        ("19:00", "20:30"),
        ("20:30", "22:00"),
        ("22:00", "23:30")
    ]
    cursor.executemany("INSERT INTO time_slots (start_time, end_time) VALUES (?, ?)", time_slots_data)

    # Field Prices (Starts empty, added by Manager)
    prices_to_insert = []

    # Services (Starts empty, added by Manager)
    services_data = []

    # Reviews (Starts empty)
    reviews_data = []

    # Employees (Starts empty)
    employees_data = []

    conn.commit()
    conn.close()
    print("Database initialization completed successfully.")

if __name__ == "__main__":
    init_db()
