import psycopg2
from datetime import datetime, timezone


class KPIUploader:
    def __init__(self, credentials_file: str):
        creds = self.read_db_credentials(credentials_file)

        self.conn = psycopg2.connect(
            host=creds["host"],
            port=int(creds["port"]),
            dbname=creds["database"],
            user=creds["user"],
            password=creds["password"],
        )
        self.conn.autocommit = True

        self._ensure_tables()

    # --------------------------------------------------
    # Credentials
    # --------------------------------------------------
    def read_db_credentials(self, filepath):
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

    # --------------------------------------------------
    # Table creation
    # --------------------------------------------------
    def _ensure_tables(self):
        with self.conn.cursor() as cur:
            # ---- System KPIs (single-row state) ----
            cur.execute("""
                CREATE TABLE IF NOT EXISTS system_kpis (
                    id INT PRIMARY KEY,
                    ts TIMESTAMPTZ NOT NULL,
                    availability DOUBLE PRECISION,
                    performance DOUBLE PRECISION,
                    quality DOUBLE PRECISION,
                    oee DOUBLE PRECISION,
                    top_stock BIGINT,
                    bot_stock BIGINT
                );
            """)

            # ---- Module KPIs (one row per module) ----
            cur.execute("""
                CREATE TABLE IF NOT EXISTS module_kpis (
                    module TEXT PRIMARY KEY,
                    ts TIMESTAMPTZ NOT NULL,
                    avg_cycle_time DOUBLE PRECISION,
                    last_cycle_time BIGINT,
                    busy_time BIGINT,
                    idle_time BIGINT,
                    state BOOLEAN
                );
            """)

            # ---- Order status snapshot ----
            cur.execute("""
                CREATE TABLE IF NOT EXISTS order_status (
                    order_number TEXT PRIMARY KEY,
                    ongoing_units TEXT[],
                    completed_units TEXT[]
                );
            """)

    # --------------------------------------------------
    # Upload system KPIs (UPSERT)
    # --------------------------------------------------
    def upload_system_kpis(self, parser):
        try:
            ts = datetime.now(timezone.utc)

            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO system_kpis
                    (id, ts, availability, performance, quality, oee, top_stock, bot_stock)
                    VALUES (1, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        ts = EXCLUDED.ts,
                        availability = EXCLUDED.availability,
                        performance = EXCLUDED.performance,
                        quality = EXCLUDED.quality,
                        oee = EXCLUDED.oee,
                        top_stock = EXCLUDED.top_stock,
                        bot_stock = EXCLUDED.bot_stock;
                    """,
                    (
                        ts,
                        parser.get_availablility(),
                        parser.get_performance(),
                        parser.get_quality(),
                        parser.get_oee(),
                        parser.get_top_stock(),
                        parser.get_bot_stock(),
                    )
                )
        except Exception as e:
            print(f"[INFO] Error calculating system KPIs: {e}")

    # --------------------------------------------------
    # Upload module KPIs (UPSERT)
    # --------------------------------------------------
    def upload_module_kpis(self, parser):
        try:
            ts = datetime.now(timezone.utc)

            avg_cycles = parser.get_avg_cycle()
            last_cycles = parser.get_last_cycle()
            busy_idle = parser.get_busy_idle()

            last_map = {m["module"]: m["last_cycle_time"] for m in last_cycles}
            busy_map = {m["module"]: m for m in busy_idle}

            state_map = {
                row["station_name"]
                .lower()
                .replace(" ", "_"): row["state"] == "true"
                for row in parser.get_module_states()
            }


            with self.conn.cursor() as cur:
                for entry in avg_cycles:
                    module = entry["module"]

                    if module != "stock_levels" and module != "accelerometer_station_state":
                        cur.execute(
                            """
                            INSERT INTO module_kpis
                            (module, ts, avg_cycle_time, last_cycle_time, busy_time, idle_time, state)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            ON CONFLICT (module) DO UPDATE SET
                                ts = EXCLUDED.ts,
                                avg_cycle_time = EXCLUDED.avg_cycle_time,
                                last_cycle_time = EXCLUDED.last_cycle_time,
                                busy_time = EXCLUDED.busy_time,
                                idle_time = EXCLUDED.idle_time,
                                state = EXCLUDED.state;
                            """,
                            (
                                module,
                                ts,
                                entry["avg_cycle_time"],
                                last_map.get(module),
                                busy_map[module]["busy_time"],
                                busy_map[module]["idle_time"],
                                state_map.get(module),
                            )
                        )
        except Exception as e:
            print(f"[INFO] Error calculating module KPIs: {e}")

    # --------------------------------------------------
    # Upload order status (WIPE + INSERT)
    # --------------------------------------------------
    def upload_order_status(self, parser):
        try:
            orders = parser.get_order_status()

            with self.conn.cursor() as cur:
                # Wipe table
                cur.execute("DELETE FROM order_status;")

                # Insert snapshot
                for order_number, data in orders.items():
                    cur.execute(
                        """
                        INSERT INTO order_status
                        (order_number, ongoing_units, completed_units)
                        VALUES (%s, %s, %s);
                        """,
                        (
                            order_number,
                            data["ongoing_units"],
                            data["completed_units"],
                        )
                    )
        except Exception as e:
            print(f"[INFO] Error calculating order status: {e}")

    # --------------------------------------------------
    # Cleanup
    # --------------------------------------------------
    def close(self):
        self.conn.close()