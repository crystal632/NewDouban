import os
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


def get_db_connection():
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row
    )


if __name__ == "__main__":
    with get_db_connection() as conn:
        result = conn.execute("""
            SELECT
                current_database() AS database,
                current_user AS username,
                version() AS version
        """).fetchone()

        print("DATABASE CONNECTION SUCCESS")
        for key, value in result.items():
            print(f"{key}: {value}")
