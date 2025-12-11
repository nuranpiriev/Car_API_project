import pymysql
import csv

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "nuran123",
}

DB_NAME = "turboaz_db"


def parse_price(text):
    if not text:
        return None
    t = text.replace(" ", "").lower()
    if "azn" in t:
        num = t.replace("azn", "")
        try:
            return float(num)
        except ValueError:
            return None
    if "$" in t:
        num = t.replace("$", "")
        try:
            return float(num) * 1.7
        except ValueError:
            return None
    try:
        return float(t)
    except ValueError:
        return None


def parse_mileage(text):
    if not text:
        return None
    t = (
        text.lower()
        .replace(" ", "")
        .replace("km", "")
        .replace(".", "")
    )
    try:
        return float(t)
    except ValueError:
        return None


def create_connection(with_db=False):
    config = DB_CONFIG.copy()
    if with_db:
        config["database"] = DB_NAME
    conn = pymysql.connect(**config)
    conn.autocommit(True)
    return conn


def init_database():
    print("[STEP] init_database()")
    try:
        conn = create_connection(with_db=False)
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS {DB_NAME} "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        cursor.close()
        conn.close()
        print("[OK] Database created or already exists:", DB_NAME)
    except Exception as e:
        print("[ERROR] init_database:", repr(e))


def create_tables():
    print("[STEP] create_tables()")
    conn = create_connection(with_db=True)
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS logs;")
    cursor.execute("DROP TABLE IF EXISTS cars;")

    create_cars_table_sql = """
    CREATE TABLE cars (
        id INT AUTO_INCREMENT PRIMARY KEY,
        Sheher VARCHAR(100),
        Marka VARCHAR(100),
        Model VARCHAR(100),
        Buraxilish_ili INT,
        Ban_novu VARCHAR(100),
        Reng VARCHAR(100),
        Muherrikin_hecmi VARCHAR(50),
        Muherrikin_gucu VARCHAR(50),
        Yanacaq_novu VARCHAR(50),
        Yurush DECIMAL(12,2),
        Suretler_qutusu VARCHAR(50),
        Oturucu VARCHAR(50),
        Yeni VARCHAR(10),
        Qiymet DECIMAL(12,2),
        Extra_Info TEXT,
        Seller_comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """

    create_logs_table_sql = """
    CREATE TABLE logs (
        id INT AUTO_INCREMENT PRIMARY KEY,
        car_id INT,
        operation VARCHAR(50),
        info TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


    cursor.execute(create_cars_table_sql)
    cursor.execute(create_logs_table_sql)

    cursor.close()
    conn.close()
    print("[OK] Tables created")


def import_csv_to_cars(csv_path="turboaz.csv"):
    print("[STEP] import_csv_to_cars()")
    conn = create_connection(with_db=True)
    cursor = conn.cursor()

    insert_sql = """
        INSERT INTO cars (
            Sheher, Marka, Model, Buraxilish_ili, Ban_novu, Reng,
            Muherrikin_hecmi, Muherrikin_gucu, Yanacaq_novu, Yurush,
            Suretler_qutusu, Oturucu, Yeni, Qiymet, Extra_Info, Seller_comment
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            rows.append(
                (
                    row["Sheher"],
                    row["Marka"],
                    row["Model"],
                    int(row["Buraxilish ili"]) if row["Buraxilish ili"] else None,
                    row["Ban novu"],
                    row["Reng"],
                    row["Muherrikin hecmi"],
                    row["Muherrikin gucu"],
                    row["Yanacaq novu"],
                    parse_mileage(row["Yurush"]),
                    row["Suretler qutusu"],
                    row["Oturucu"],
                    row["Yeni"],
                    parse_price(row["Qiymet"]),
                    row["Extra Info"],
                    row["Seller comment"],
                )
            )

        cursor.executemany(insert_sql, rows)
        conn.commit()

    cursor.close()
    conn.close()
    print("[OK] Imported", len(rows), "rows")


def create_stored_procedure():
    print("[STEP] create_stored_procedure()")
    conn = create_connection(with_db=True)
    cursor = conn.cursor()

    cursor.execute("DROP PROCEDURE IF EXISTS AddCar;")

    proc_sql = """
    CREATE PROCEDURE AddCar(
        IN p_Sheher VARCHAR(100),
        IN p_Marka VARCHAR(100),
        IN p_Model VARCHAR(100),
        IN p_Buraxilish_ili INT,
        IN p_Ban_novu VARCHAR(100),
        IN p_Reng VARCHAR(100),
        IN p_Muherrikin_hecmi VARCHAR(50),
        IN p_Muherrikin_gucu VARCHAR(50),
        IN p_Yanacaq_novu VARCHAR(50),
        IN p_Yurush DECIMAL(12,2),
        IN p_Suretler_qutusu VARCHAR(50),
        IN p_Oturucu VARCHAR(50),
        IN p_Yeni VARCHAR(10),
        IN p_Qiymet DECIMAL(12,2),
        IN p_Extra_Info TEXT,
        IN p_Seller_comment TEXT
    )
    BEGIN
        INSERT INTO cars (
            Sheher, Marka, Model, Buraxilish_ili, Ban_novu, Reng,
            Muherrikin_hecmi, Muherrikin_gucu, Yanacaq_novu, Yurush,
            Suretler_qutusu, Oturucu, Yeni, Qiymet, Extra_Info, Seller_comment
        )
        VALUES (
            p_Sheher, p_Marka, p_Model, p_Buraxilish_ili, p_Ban_novu, p_Reng,
            p_Muherrikin_hecmi, p_Muherrikin_gucu, p_Yanacaq_novu, p_Yurush,
            p_Suretler_qutusu, p_Oturucu, p_Yeni, p_Qiymet, p_Extra_Info, p_Seller_comment
        );
    END
    """

    cursor.execute(proc_sql)
    cursor.close()
    conn.close()
    print("[OK] Stored procedure created")


def create_trigger():
    print("[STEP] create_trigger()")
    conn = create_connection(with_db=True)
    cursor = conn.cursor()

    cursor.execute("DROP TRIGGER IF EXISTS after_insert_car;")
    cursor.execute("DROP TRIGGER IF EXISTS after_update_car;")
    cursor.execute("DROP TRIGGER IF EXISTS after_delete_car;")

    trigger_insert = """
    CREATE TRIGGER after_insert_car
    AFTER INSERT ON cars
    FOR EACH ROW
    BEGIN
        INSERT INTO logs (operation, car_id, info)
        VALUES (
            'INSERT_CAR',
            NEW.id,
            CONCAT(
                'New car inserted: ', NEW.Marka, ' ', NEW.Model,
                ', city=', NEW.Sheher,
                ', price=', NEW.Qiymet
            )
        );
    END
    """

    trigger_update = """
    CREATE TRIGGER after_update_car
    AFTER UPDATE ON cars
    FOR EACH ROW
    BEGIN
        INSERT INTO logs (operation, car_id, info)
        VALUES (
            'UPDATE_CAR',
            NEW.id,
            CONCAT(
                'Car updated: ', NEW.Marka, ' ', NEW.Model,
                ', old_price=', OLD.Qiymet,
                ', new_price=', NEW.Qiymet
            )
        );
    END
    """

    trigger_delete = """
    CREATE TRIGGER after_delete_car
    AFTER DELETE ON cars
    FOR EACH ROW
    BEGIN
        INSERT INTO logs (operation, car_id, info)
        VALUES (
            'DELETE_CAR',
            OLD.id,
            CONCAT(
                'Car deleted: ', OLD.Marka, ' ', OLD.Model,
                ', price=', OLD.Qiymet
            )
        );
    END
    """

    cursor.execute(trigger_insert)
    cursor.execute(trigger_update)
    cursor.execute(trigger_delete)

    cursor.close()
    conn.close()
    print("[OK] Triggers created")
    print("[STEP] create_trigger()")
    conn = create_connection(with_db=True)
    cursor = conn.cursor()

    cursor.execute("DROP TRIGGER IF EXISTS after_insert_car;")

    trigger_sql = """
    CREATE TRIGGER after_insert_car
    AFTER INSERT ON cars
    FOR EACH ROW
    BEGIN
        INSERT INTO logs (operation, info)
        VALUES (
            'INSERT_CAR',
            CONCAT(
                'New car: ', NEW.Marka, ' ', NEW.Model,
                ', city=', NEW.Sheher,
                ', price=', NEW.Qiymet
            )
        );
    END
    """

    cursor.execute(trigger_sql)
    cursor.close()
    conn.close()
    print("[OK] Trigger created")


def main():
    print("=== DB setup start ===")
    init_database()
    create_tables()
    import_csv_to_cars("turboaz.csv")
    create_stored_procedure()
    create_trigger()
    print("=== DB setup completed ===")


if __name__ == "__main__":
    main()
