from backend.database import get_db_connection

def insert_customer(name, age, income, score, segment):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO customers (name, age, annual_income, spending_score, segment) VALUES (?, ?, ?, ?, ?)",
        (name, age, income, score, segment)
    )
    conn.commit()
    conn.close()

def fetch_all_customers():
    conn = get_db_connection()
    customers = conn.execute("SELECT * FROM customers").fetchall()
    conn.close()
    return [dict(c) for c in customers]