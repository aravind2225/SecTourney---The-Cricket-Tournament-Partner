
from dotenv import load_dotenv
import psycopg
import os

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "sectourney"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "")
}

REQUIRED_TABLES = [
    "tournaments",
    "teams",
    "players",
    "player_aliases",
    "matches",
    "innings",
    "batting_performances",
    "bowling_performances",
    "match_officials"
]


def test_database():

    print("\n" + "=" * 50)
    print("       SECTOURNEY DATABASE DIAGNOSTICS")
    print("=" * 50)

    try:

        with psycopg.connect(**DB_CONFIG) as conn:

            print("\n[PASS] PostgreSQL connection successful")

            with conn.cursor() as cur:

                # 1. Database information
                cur.execute("""
                    SELECT
                        current_database(),
                        version()
                """)

                db_name, version = cur.fetchone()

                print(f"\nDatabase: {db_name}")
                print(f"Version: {version.split(',')[0]}")

                # 2. Check required tables
                print("\n--- TABLE VERIFICATION ---")

                cur.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                """)

                existing_tables = {
                    row[0] for row in cur.fetchall()
                }

                for table in REQUIRED_TABLES:

                    if table in existing_tables:
                        print(f"[PASS] {table}")
                    else:
                        print(f"[FAIL] {table} is missing")

                missing = [
                    t for t in REQUIRED_TABLES
                    if t not in existing_tables
                ]

                if missing:
                    raise RuntimeError(
                        f"Missing tables: {missing}"
                    )

                # 3. Test tournament insertion and retrieval
                print("\n--- INSERT / SELECT TEST ---")

                cur.execute("""
                    INSERT INTO tournaments (
                        name,
                        format,
                        overs,
                        win_points
                    )
                    VALUES (
                        'SECTOURNEY_DB_TEST',
                        'T20',
                        20,
                        2
                    )
                    RETURNING id, name
                """)

                tournament_id, name = cur.fetchone()

                print(
                    f"[PASS] Tournament inserted: "
                    f"{name} (ID: {tournament_id})"
                )

                cur.execute("""
                    SELECT name
                    FROM tournaments
                    WHERE id = %s
                """, (tournament_id,))

                result = cur.fetchone()

                assert result is not None
                assert result[0] == name

                print("[PASS] Tournament retrieval successful")

                # 4. Test rollback
                conn.rollback()

                cur.execute("""
                    SELECT id
                    FROM tournaments
                    WHERE name = 'SECTOURNEY_DB_TEST'
                """)

                result = cur.fetchone()

                if result is None:
                    print("[PASS] Transaction rollback successful")
                else:
                    raise RuntimeError(
                        "Test tournament was not rolled back"
                    )

        print("\n" + "=" * 50)
        print("       ALL DATABASE TESTS PASSED")
        print("=" * 50)

    except Exception as error:

        print("\n[FAIL] DATABASE TEST FAILED")
        print(f"Error: {error}")

        print("\nCheck:")
        print("1. PostgreSQL server is running.")
        print("2. Database 'sectourney' exists.")
        print("3. .env credentials are correct.")
        print("4. schema.sql was executed successfully.")

        raise


if __name__ == "__main__":
    test_database()
