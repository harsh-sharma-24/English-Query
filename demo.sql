

-- Reset auto-increment counters for MySQL (optional but good practice)
-- For other databases like PostgreSQL or SQLite, the syntax would differ.
CREATE TABLE users (
    user_id INTEGER PRIMARY KEY, name TEXT, email TEXT, country TEXT,
    status TEXT, created_at DATETIME
);
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY, product_name TEXT, category TEXT, price DECIMAL
);
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY, user_id INTEGER, product_id INTEGER,
    quantity INTEGER, total_price DECIMAL, order_date DATETIME
);
ALTER TABLE users AUTO_INCREMENT = 1;
ALTER TABLE products AUTO_INCREMENT = 1;
ALTER TABLE orders AUTO_INCREMENT = 1;

-- --- Populate 'users' table ---
INSERT INTO users (user_id, name, email, country, status, created_at) VALUES
(1, 'Alice Johnson', 'alice.j@example.com', 'USA', 'active', '2023-01-15 10:30:00'),
(2, 'Bob Williams', 'bob.w@example.com', 'Canada', 'active', '2023-02-20 11:00:00'),
(3, 'Charlie Brown', 'charlie.b@example.com', 'USA', 'inactive', '2023-03-05 12:15:00'),
(4, 'Diana Miller', 'diana.m@example.com', 'UK', 'active', '2023-04-10 14:00:00'),
(5, 'Ethan Davis', 'ethan.d@example.com', 'Australia', 'active', '2023-05-25 09:45:00'),
(6, 'Fiona Garcia', 'fiona.g@example.com', 'Canada', 'inactive', '2023-06-12 18:00:00');

-- --- Populate 'products' table ---
INSERT INTO products (product_id, product_name, category, price) VALUES
(1, 'Laptop Pro', 'Electronics', 1200.00),
(2, 'Wireless Mouse', 'Electronics', 25.50),
(3, 'Ergonomic Keyboard', 'Electronics', 75.00),
(4, 'The Art of SQL', 'Books', 45.99),
(5, 'Modern Coffee Table', 'Furniture', 180.75),
(6, 'Desk Lamp', 'Furniture', 35.20),
(7, 'Cloud Hosting - 1 Year', 'Services', 300.00);

-- --- Populate 'orders' table ---
-- These orders link users and products
INSERT INTO orders (order_id, user_id, product_id, quantity, total_price, order_date) VALUES
(1, 1, 1, 1, 1200.00, '2023-06-01 11:00:00'),
(2, 1, 2, 1, 25.50, '2023-06-01 11:05:00'),
(3, 2, 4, 2, 91.98, '2023-06-05 14:20:00'),
(4, 4, 3, 1, 75.00, '2023-06-10 09:00:00'),
(5, 5, 5, 1, 180.75, '2023-06-12 16:45:00'),
(6, 2, 1, 1, 1200.00, '2023-07-02 10:00:00'),
(7, 1, 7, 1, 300.00, '2023-07-15 13:00:00'),
(8, 4, 2, 2, 51.00, '2023-07-20 17:30:00');
select * from users;
Select * from products;
Select * from orders;