import psycopg2
import psycopg2.extras
from typing import Dict, List, Any


class DBReader:
    def __init__(self, credentials_file: str):
        self.config = self._read_credentials(credentials_file)

        self.conn = psycopg2.connect(
            user=self.config["user"],
            password=self.config["password"],
            host=self.config["host"],
            port=int(self.config["port"]),
            dbname=self.config["database"],
        )

    def _read_credentials(self, filepath: str) -> Dict[str, str]:
        """
        Reads key=value pairs from a text file.
        """
        config = {}

        with open(filepath, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                key, value = line.split("=", 1)
                config[key.strip()] = value.strip()

        required = {"user", "password", "host", "port", "database"}
        missing = required - config.keys()
        if missing:
            raise ValueError(f"Missing credentials: {missing}")

        return config

    def fetch_all(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Fetches ALL tables and ALL rows from the database.

        Returns:
        {
            "table_name": [
                {column: value, ...},
                ...
            ],
            ...
        }
        """
        data: Dict[str, List[Dict[str, Any]]] = {}

        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # Discover all tables in public schema
            cur.execute("""
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public';
            """)

            tables = [row["tablename"] for row in cur.fetchall()]

            for table in tables:
                cur.execute(f'SELECT * FROM "{table}";')
                data[table] = cur.fetchall()

        return data

    def close(self):
        self.conn.close()