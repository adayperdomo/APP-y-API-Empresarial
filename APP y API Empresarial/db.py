# db.py
# Acceso a la base de datos usando sqlite3 y SQL directo
# Licorería & Tabaco Aday

import sqlite3
from contextlib import contextmanager
from typing import Optional, List, Any

# Ruta del archivo SQLite
DB_PATH = "licoreria_aday.db"

# Context manager para abrir y cerrar la conexión automáticamente
@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acceder a columnas por nombre
    conn.execute("PRAGMA foreign_keys = ON")  # Activar claves foráneas
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

# ---------- INICIALIZACIÓN ----------

def init_db():
    """Crea las tablas si no existen."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT    NOT NULL,
                category TEXT    NOT NULL,
                brand    TEXT    NOT NULL,
                price    REAL    NOT NULL,
                stock    INTEGER NOT NULL DEFAULT 0
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name  TEXT    NOT NULL,
                customer_email TEXT    NOT NULL,
                status         TEXT    NOT NULL DEFAULT 'CREADO',
                total          REAL    NOT NULL DEFAULT 0.0
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS order_lines (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id   INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity   INTEGER NOT NULL,
                unit_price REAL    NOT NULL,
                FOREIGN KEY(order_id)   REFERENCES orders(id),
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
        """)

def seed_data():
    """Inserta datos de ejemplo si la base de datos está vacía."""
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) as c FROM products").fetchone()["c"]
        if count > 0:
            return  # Ya tiene datos, no duplicar

        conn.executemany(
            "INSERT INTO products(name, category, brand, price, stock) VALUES(?,?,?,?,?)",
            [
                # Licores
                ("Jägermeister 70cl",      "Licores", "Jägermeister",  17.99,  30),
                ("Jack Daniel's 70cl",     "Licores", "Jack Daniel's", 22.50,  25),
                ("Bacardi Carta Blanca",   "Licores", "Bacardi",       12.99,  40),
                ("Absolut Vodka 70cl",     "Licores", "Absolut",       14.99,  35),
                ("Hendrick's Gin 70cl",    "Licores", "Hendrick's",    29.99,  15),
                ("Estrella Damm x6",       "Licores", "Estrella Damm",  6.50,  60),
                # Tabaco
                ("Marlboro Red x20",       "Tabaco",  "Marlboro",       5.20,  100),
                ("Camel Blue x20",         "Tabaco",  "Camel",          5.10,  100),
                ("Winston Classic x20",    "Tabaco",  "Winston",        4.90,   80),
                ("Cohiba Siglo I (puro)",   "Tabaco",  "Cohiba",        12.50,   20),
                ("Tabaco Amber Leaf 30g",  "Tabaco",  "Amber Leaf",     7.30,   50),
                # Accesorios
                ("Mechero BIC Classic",    "Accesorios", "BIC",          1.20,  200),
                ("Encendedor Zippo",       "Accesorios", "Zippo",       19.99,   15),
                ("Cenicero de cristal",    "Accesorios", "Genérico",    8.50,   30),
                ("Maquina liar tabaco",    "Accesorios", "OCB",          4.99,   40),
                ("Papel de fumar OCB",     "Accesorios", "OCB",          0.90,  150),
            ],
        )

# ---------- CONSULTAS DE PRODUCTOS ----------

def db_list_products(q, category, brand, min_price, max_price):
    sql = "SELECT id, name, category, brand, price, stock FROM products WHERE 1=1"
    params: list[Any] = []

    if q:
        sql += " AND name LIKE ?"
        params.append(f"%{q}%")
    if category:
        sql += " AND category = ?"
        params.append(category)
    if brand:
        sql += " AND brand = ?"
        params.append(brand)
    if min_price is not None:
        sql += " AND price >= ?"
        params.append(min_price)
    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)

    sql += " ORDER BY category, name"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def db_get_product(product_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, category, brand, price, stock FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()
    return dict(row) if row else None

# ---------- CONSULTAS DE PEDIDOS ----------

def db_create_order(customer_name, customer_email, lines):
    with get_conn() as conn:
        # Crear pedido vacío
        cur = conn.execute(
            "INSERT INTO orders(customer_name, customer_email, status, total) VALUES(?,?,?,?)",
            (customer_name, customer_email, "CREADO", 0.0)
        )
        order_id = cur.lastrowid
        total = 0.0

        for line in lines:
            product = conn.execute(
                "SELECT id, name, price, stock FROM products WHERE id = ?",
                (line.product_id,)
            ).fetchone()

            if not product:
                raise ValueError(f"El producto con ID {line.product_id} no existe")
            if product["stock"] < line.quantity:
                raise ValueError(
                    f"Stock insuficiente para '{product['name']}'. "
                    f"Disponible: {product['stock']}, Solicitado: {line.quantity}"
                )

            unit_price = float(product["price"])
            total += unit_price * line.quantity

            # Insertar línea de pedido
            conn.execute(
                "INSERT INTO order_lines(order_id, product_id, quantity, unit_price) VALUES(?,?,?,?)",
                (order_id, line.product_id, line.quantity, unit_price)
            )
            # Reducir stock
            conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (line.quantity, line.product_id)
            )

        # Actualizar total del pedido
        conn.execute(
            "UPDATE orders SET total = ? WHERE id = ?",
            (total, order_id)
        )

        row = conn.execute(
            "SELECT id, customer_name, customer_email, status, total FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()
    return dict(row)

def db_list_orders(status, customer_email):
    sql = "SELECT id, customer_name, customer_email, status, total FROM orders WHERE 1=1"
    params: list[Any] = []

    if status:
        sql += " AND status = ?"
        params.append(status)
    if customer_email:
        sql += " AND customer_email = ?"
        params.append(customer_email)

    sql += " ORDER BY id DESC"
    with get_conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]

def db_get_order(order_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, customer_name, customer_email, status, total FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()
    return dict(row) if row else None

def db_update_order_status(order_id, new_status):
    with get_conn() as conn:
        conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id)
        )
        row = conn.execute(
            "SELECT id, customer_name, customer_email, status, total FROM orders WHERE id = ?",
            (order_id,)
        ).fetchone()
    return dict(row) if row else None

# ---------- ESTADÍSTICAS ----------

def db_stats_by_category():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT category, COUNT(*) as total_products, SUM(stock) as total_stock
            FROM products
            GROUP BY category
            ORDER BY category
        """).fetchall()
    return [dict(r) for r in rows]

def db_stats_by_status():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT status, COUNT(*) as total_orders, ROUND(SUM(total), 2) as total_revenue
            FROM orders
            GROUP BY status
            ORDER BY status
        """).fetchall()
    return [dict(r) for r in rows]