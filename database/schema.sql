CREATE DATABASE IF NOT EXISTS enterprise_billing_db;
USE enterprise_billing_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('Admin', 'Employee') NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    status ENUM('Active', 'Inactive') DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS suppliers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    contact_number VARCHAR(15) NOT NULL,
    email VARCHAR(100),
    gst_number VARCHAR(15),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS customers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone_number VARCHAR(15) UNIQUE NOT NULL,
    email VARCHAR(100),
    address TEXT,
    gst_number VARCHAR(15),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_code VARCHAR(50) UNIQUE NOT NULL,
    barcode VARCHAR(100) UNIQUE,
    name VARCHAR(150) NOT NULL,
    category_id INT,
    brand VARCHAR(100),
    unit VARCHAR(20) DEFAULT 'Pcs',
    purchase_price DECIMAL(12,2) NOT NULL,
    selling_price DECIMAL(12,2) NOT NULL,
    gst_percentage DECIMAL(5,2) NOT NULL,
    hsn_code VARCHAR(20),
    current_stock INT NOT NULL DEFAULT 0,
    minimum_stock INT NOT NULL DEFAULT 5,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sales (
    id INT AUTO_INCREMENT PRIMARY KEY,
    invoice_number VARCHAR(50) UNIQUE NOT NULL,
    customer_id INT,
    sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sub_total DECIMAL(12,2) NOT NULL,
    total_gst DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(12,2) DEFAULT 0.00,
    grand_total DECIMAL(12,2) NOT NULL,
    payment_mode ENUM('Cash', 'UPI', 'Card') NOT NULL,
    created_by_user_id INT,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (created_by_user_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sale_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sale_id INT,
    product_id INT,
    quantity INT NOT NULL,
    rate DECIMAL(12,2) NOT NULL,
    gst_percentage DECIMAL(5,2) NOT NULL,
    cgst_amount DECIMAL(12,2) NOT NULL,
    sgst_amount DECIMAL(12,2) NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS company (
    id INT PRIMARY KEY DEFAULT 1,
    name VARCHAR(150) NOT NULL,
    gstin VARCHAR(15) NOT NULL,
    address TEXT NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(15),
    footer_note TEXT,
    CONSTRAINT single_row CHECK (id = 1)
) ENGINE=InnoDB;

-- Seed initial admin user safely (password: admin123)
INSERT INTO users (username, password_hash, role, full_name, status)
VALUES ('admin', '$2b$12$K9vBCpTqEubp2gCgqP7YgO0E32Lskb1y/2yW9nBExXOnq7h6Z2w3C', 'Admin', 'System Administrator', 'Active')
ON DUPLICATE KEY UPDATE username=username;

-- Seed default corporate layout
INSERT INTO company (id, name, gstin, address, email, phone, footer_note)
VALUES (1, 'Global Trading Enterprise LLP', '22AAAAA0000A1Z5', 'Building 4B, Tech Park, Phase-2, Industrial Area, IN', 'billing@globaltrade.com', '+919876543210', 'Thank you for your business! Items once sold are subject to terms and conditions.')
ON DUPLICATE KEY UPDATE name=name;