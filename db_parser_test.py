from db_reader import DBReader
from db_parser import DBParser

reader = DBReader("db_credentials_local.txt")
parser = DBParser()

db_data = reader.fetch_all()
parser.update(db_data)

if parser.is_loaded:
    ## MODULE INFO
    avg_cycle = parser.get_avg_cycle()
    print(f"Average cycle times:")
    print(f"{avg_cycle}\n")

    last_cycle = parser.get_last_cycle()
    print(f"Last cycle times:")
    print(f"{last_cycle}\n")

    busy_idle = parser.get_busy_idle()
    print(f"Busy/idle times:")
    print(f"{busy_idle}\n")

    #SYSTEM INFO
    orders = parser.get_order_status()
    print("Order status:")
    print(f"{orders}\n")

    quality = parser.get_quality()
    print("Quality:")
    print(f"{quality}\n")

    performance = parser.get_performance()
    print("Performance:")
    print(f"{performance}\n")

    availability = parser.get_availablility()
    print(f"Availability:")
    print(f"{availability}\n")

    oee = parser.get_oee()
    print(f"Overall Equipment Efficiency (OEE):")
    print(f"{oee}\n")

    module_states = parser.get_module_states()
    print(f"Module States:")
    print(f"{module_states}\n")

    top_stock = parser.get_top_stock()
    bot_stock = parser.get_bot_stock()
    print("Stock levels:")
    print(f"top: {top_stock} bot: {bot_stock}")
    


reader.close()