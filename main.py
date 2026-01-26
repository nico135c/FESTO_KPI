from db_reader import DBReader
from db_parser import DBParser
from kpi_uploader import KPIUploader
import time


def main():
    LOCAL_DB_CREDENTIALS = "db_credentials_local.txt"
    REMOTE_DB_CREDENTIALS = "db_credentials.txt"

    UPDATE_INTERVAL_SECONDS = 2

    reader = DBReader(LOCAL_DB_CREDENTIALS)
    parser = DBParser()
    uploader = KPIUploader(REMOTE_DB_CREDENTIALS)

    print("[INFO] KPI calculator started")

    try:
        while True:
            raw_data = reader.fetch_all()
            parser.update(raw_data)

            uploader.upload_system_kpis(parser)
            uploader.upload_module_kpis(parser)
            uploader.upload_order_status(parser)

            print("[INFO] KPIs updated successfully")
            time.sleep(UPDATE_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\n[INFO] KPI calculator stopped by user")

    finally:
        reader.close()
        uploader.close()
        print("[INFO] Connections closed")


if __name__ == "__main__":
    main()