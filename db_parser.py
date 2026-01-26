from typing import Dict, List, Any
from datetime import datetime, timezone


class DBParser:
    def __init__(self):
        self.raw = {}
        self.is_loaded = False
        self.ideal_cycle_time = 197968

        self.system_info = []
        self.station_states = []
        self.modules = {}

    # --------------------------------------------------
    # Data lifecycle
    # --------------------------------------------------
    def update(self, db_data):
        self.raw = db_data or {}

        self.system_info = self.raw.get("system_info", [])
        self.station_states = self.raw.get("station_states", [])

        self.modules = {
            table: rows
            for table, rows in self.raw.items()
            if table not in ("system_info", "station_states")
        }

        self.is_loaded = bool(self.raw)

    # --------------------------------------------------
    # Generic helpers
    # --------------------------------------------------
    def get_module_rows(self, module):
        return self.modules.get(module, [])

    # --------------------------------------------------
    # KPI Logic – MODULE INFO
    # --------------------------------------------------
    def get_avg_cycle(self):
        try:
            results = []
            for module in self.modules:
                name = module.replace("_logs", "")
                data = self.get_module_rows(module)
                cycle_times = [row["cycle_time"] for row in data if row.get("cycle_time") is not None]

                avg = sum(cycle_times) / len(cycle_times) if cycle_times else None

                results.append({
                    "module": name,
                    "avg_cycle_time": avg
                })
            return results
        except Exception:
            return []

    def get_last_cycle(self):
        try:
            results = []
            for module in self.modules:
                name = module.replace("_logs", "")
                data = self.get_module_rows(module)
                cycle_times = [row["cycle_time"] for row in data if row.get("cycle_time") is not None]

                last_cycle_time = cycle_times[-1] if cycle_times else None

                results.append({
                    "module": name,
                    "last_cycle_time": last_cycle_time
                })
            return results
        except Exception:
            return []

    def get_busy_idle(self):
        try:
            results = []
            system_start = self.system_info[0]["system_start"]
            total_uptime = int((datetime.now(timezone.utc) - system_start).total_seconds() * 1000)

            for module in self.modules:
                name = module.replace("_logs", "")
                data = self.get_module_rows(module)
                cycle_times = [row["cycle_time"] for row in data if row.get("cycle_time") is not None]

                busy_time = int(sum(cycle_times)) if cycle_times else 0

                results.append({
                    "module": name,
                    "busy_time": busy_time,
                    "idle_time": total_uptime - busy_time
                })
            return results
        except Exception:
            return []

    # --------------------------------------------------
    # KPI Logic – ORDER STATUS
    # --------------------------------------------------
    def get_bot_stock(self):
        rows = self.get_module_rows("stock_levels")

        latest = {}

        for row in rows:
            module = row["module"]
            ts = row["created_at"]

            if module not in latest or ts > latest[module]["created_at"]:
                latest[module] = row

        stock = latest.get("Bottom Cover Stocklevel")

        return stock["stock_level"] if stock else None
    
    def get_top_stock(self):
        rows = self.get_module_rows("stock_levels")

        latest = {}

        for row in rows:
            module = row["module"]
            ts = row["created_at"]

            if module not in latest or ts > latest[module]["created_at"]:
                latest[module] = row

        stock = latest.get("Top Cover Stocklevel")

        return stock["stock_level"] if stock else None

    def units_started(self):
        try:
            rows = self.get_module_rows("bottom_cover_module_logs")
            return {
                (row["order_number"], row["order_position"])
                for row in rows
                if row.get("order_number") and row.get("order_position")
            }
        except Exception:
            return set()

    def units_completed(self):
        try:
            rows = self.get_module_rows("end_module_logs")
            return {
                (row["order_number"], row["order_position"])
                for row in rows
                if row.get("order_number") and row.get("order_position")
            }
        except Exception:
            return set()

    def get_order_status(self):
        try:
            started = self.units_started()
            completed = self.units_completed()

            ongoing = started - completed
            finished = started & completed

            orders = {}

            for order_number, order_position in ongoing:
                orders.setdefault(order_number, {
                    "ongoing_units": [],
                    "completed_units": []
                })
                orders[order_number]["ongoing_units"].append(order_position)

            for order_number, order_position in finished:
                orders.setdefault(order_number, {
                    "ongoing_units": [],
                    "completed_units": []
                })
                orders[order_number]["completed_units"].append(order_position)

            return orders
        except Exception:
            return {}

    # --------------------------------------------------
    # KPI Logic – SYSTEM KPIs
    # --------------------------------------------------
    def get_quality(self):
        try:
            total_units = len(self.raw.get("end_module_logs", []))
            bad_units = len(self.raw.get("error_module_logs", []))
            return (total_units - bad_units) / total_units if total_units else 0.0
        except Exception:
            return 0.0

    def get_performance(self):
        try:
            total_units = len(self.raw.get("end_module_logs", []))
            system_start = self.system_info[0]["system_start"]
            total_uptime = int((datetime.now(timezone.utc) - system_start).total_seconds() * 1000)
            downtime = self.system_info[0]["total_downtime"]
            operating_time = total_uptime - downtime

            return (self.ideal_cycle_time * total_units) / operating_time if operating_time > 0 else 0.0
        except Exception:
            return 0.0

    def get_availablility(self):
        try:
            system_start = self.system_info[0]["system_start"]
            total_uptime = int((datetime.now(timezone.utc) - system_start).total_seconds() * 1000)
            downtime = self.system_info[0]["total_downtime"]
            operating_time = total_uptime - downtime

            return operating_time / total_uptime if total_uptime > 0 else 0.0
        except Exception:
            return 0.0

    def get_oee(self):
        try:
            return (
                self.get_availablility()
                * self.get_performance()
                * self.get_quality()
            )
        except Exception:
            return 0.0

    # --------------------------------------------------
    # Module states
    # --------------------------------------------------
    def get_module_states(self):
        try:
            return self.station_states
        except Exception:
            return []