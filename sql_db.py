import psycopg2

class SQLDB:
    def __init__(self, credentials_file):
        self.credentials = self._read_credentials(credentials_file)
        self.conn = None
        self.cur = None

    def _read_credentials(self, path):
        creds = {}
        with open(path, "r") as f:
            for line in f:
                if "=" in line:
                    key, value = line.strip().split("=", 1)
                    creds[key] = value
        return creds

    def connect(self):
        self.conn = psycopg2.connect(
            host=self.credentials["host"],
            port=self.credentials.get("port", 5432),
            user=self.credentials["user"],
            password=self.credentials["password"],
            dbname=self.credentials["database"],
            sslmode="require"
        )
        self.cur = self.conn.cursor()

    def query(self, sql, params=None):
        self.cur.execute(sql, params)
        try:
            return self.cur.fetchall()
        except psycopg2.ProgrammingError:
            # e.g. for INSERT, UPDATE, DROP (no results)
            return None

    def commit(self):
        if self.conn:
            self.conn.commit()

    def close(self):
        if self.cur:
            self.cur.close()
        if self.conn:
            self.conn.close()