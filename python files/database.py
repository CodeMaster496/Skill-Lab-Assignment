import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


def get_connection():
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        row_factory=dict_row
    )


def create_tables():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id SERIAL PRIMARY KEY,
                    ticket_text TEXT NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    priority VARCHAR(10) NOT NULL,
                    sentiment VARCHAR(20) NOT NULL,
                    assigned_team VARCHAR(100) NOT NULL,
                    suggested_reply TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                )
            """)


if __name__ == "__main__":
    create_tables()
    print("Database connected successfully!")
    print("Tickets table created successfully!")