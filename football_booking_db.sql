
CREATE DATABASE football_booking_db;
USE football_booking_db;

CREATE TABLE users (
    user_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    avatar VARCHAR(255),
    role ENUM('CUSTOMER','MANAGER','ADMIN','STAFF') NOT NULL,
    status ENUM('ACTIVE','BLOCKED') DEFAULT 'ACTIVE',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE locations (
    location_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    province VARCHAR(100),
    district VARCHAR(100),
    ward VARCHAR(100)
);

CREATE TABLE stadiums (
    stadium_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    owner_id BIGINT NOT NULL,
    location_id BIGINT,
    stadium_name VARCHAR(200) NOT NULL,
    address TEXT,
    description TEXT,
    thumbnail VARCHAR(255),
    approval_status ENUM('PENDING','APPROVED','REJECTED') DEFAULT 'PENDING',
    status ENUM('ACTIVE','MAINTENANCE','INACTIVE') DEFAULT 'ACTIVE',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users(user_id),
    FOREIGN KEY (location_id) REFERENCES locations(location_id)
);

CREATE TABLE field_types (
    type_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    type_name VARCHAR(50) NOT NULL,
    player_count INT
);

CREATE TABLE fields (
    field_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    stadium_id BIGINT NOT NULL,
    type_id BIGINT NOT NULL,
    field_name VARCHAR(100),
    status ENUM('AVAILABLE','MAINTENANCE') DEFAULT 'AVAILABLE',
    FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id),
    FOREIGN KEY (type_id) REFERENCES field_types(type_id)
);

CREATE TABLE field_images (
    image_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    field_id BIGINT,
    image_url VARCHAR(255),
    FOREIGN KEY (field_id) REFERENCES fields(field_id)
);

CREATE TABLE time_slots (
    slot_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL
);

CREATE TABLE field_prices (
    price_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    field_id BIGINT,
    slot_id BIGINT,
    day_type ENUM('WEEKDAY','WEEKEND','HOLIDAY'),
    price DECIMAL(12,2),
    FOREIGN KEY (field_id) REFERENCES fields(field_id),
    FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
);

CREATE TABLE bookings (
    booking_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT NOT NULL,
    field_id BIGINT NOT NULL,
    booking_date DATE NOT NULL,
    slot_id BIGINT NOT NULL,
    total_amount DECIMAL(12,2),
    deposit_amount DECIMAL(12,2),
    status ENUM('PENDING','CONFIRMED','COMPLETED','CANCELLED') DEFAULT 'PENDING',
    note TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES users(user_id),
    FOREIGN KEY (field_id) REFERENCES fields(field_id),
    FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
);

CREATE TABLE payments (
    payment_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    booking_id BIGINT NOT NULL,
    amount DECIMAL(12,2),
    payment_method ENUM('MOMO','VNPAY','BANKING','CASH'),
    transaction_code VARCHAR(255),
    payment_status ENUM('PENDING','SUCCESS','FAILED'),
    paid_at DATETIME,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id)
);

CREATE TABLE services (
    service_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    stadium_id BIGINT,
    service_name VARCHAR(100),
    price DECIMAL(12,2),
    stock_quantity INT,
    status BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id)
);

CREATE TABLE booking_services (
    booking_service_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    booking_id BIGINT,
    service_id BIGINT,
    quantity INT,
    unit_price DECIMAL(12,2),
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (service_id) REFERENCES services(service_id)
);

CREATE TABLE reviews (
    review_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT,
    stadium_id BIGINT,
    rating INT CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES users(user_id),
    FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id)
);

CREATE TABLE employees (
    employee_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    stadium_id BIGINT,
    user_id BIGINT,
    position VARCHAR(100),
    FOREIGN KEY (stadium_id) REFERENCES stadiums(stadium_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE find_match_posts (
    post_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id BIGINT,
    field_id BIGINT,
    match_date DATE,
    slot_id BIGINT,
    team_name VARCHAR(100),
    required_players INT,
    content TEXT,
    status ENUM('OPEN','CLOSED') DEFAULT 'OPEN',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES users(user_id),
    FOREIGN KEY (field_id) REFERENCES fields(field_id),
    FOREIGN KEY (slot_id) REFERENCES time_slots(slot_id)
);
