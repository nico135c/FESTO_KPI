import psycopg2


def read_db_credentials(filepath: str) -> dict:
    creds = {}

    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            key, value = line.split("=", 1)
            creds[key.strip()] = value.strip()

    required = {"user", "password", "host", "port", "database"}
    missing = required - creds.keys()
    if missing:
        raise ValueError(f"Missing DB credentials: {missing}")

    return creds


def wipe_database(credentials_file: str):
    creds = read_db_credentials(credentials_file)

    conn = psycopg2.connect(
        host=creds["host"],
        port=int(creds["port"]),
        dbname=creds["database"],
        user=creds["user"],
        password=creds["password"],
    )
    conn.autocommit = True

    with conn.cursor() as cur:
        # Get all tables in public schema
        cur.execute("""
            SELECT tablename
            FROM pg_tables
            WHERE schemaname = 'public';
        """)

        tables = [row[0] for row in cur.fetchall()]

        if not tables:
            print("Database is already empty.")
            return

        for table in tables:
            print(f"Dropping table: {table}")
            cur.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE;')

    conn.close()
    print("Database reset complete.")

wipe_database("db_credentials.txt")