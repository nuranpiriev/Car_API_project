from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pymysql
import statistics

app = FastAPI(title="Cars API")

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "nuran123",
    "database": "turboaz_db",
    "cursorclass": pymysql.cursors.DictCursor,
}


def get_connection():
    conn = pymysql.connect(**DB_CONFIG)
    conn.autocommit(True)
    return conn


class CarCreate(BaseModel):
    Sheher: str
    Marka: str
    Model: str
    Buraxilish_ili: int | None = None
    Ban_novu: str | None = None
    Reng: str | None = None
    Muherrikin_hecmi: str | None = None
    Muherrikin_gucu: str | None = None
    Yanacaq_novu: str | None = None
    Yurush: float | None = None
    Suretler_qutusu: str | None = None
    Oturucu: str | None = None
    Yeni: str | None = None
    Qiymet: float | None = None
    Extra_Info: str | None = None
    Seller_comment: str | None = None

class CarUpdate(BaseModel):
    Sheher: str | None = None
    Marka: str | None = None
    Model: str | None = None
    Buraxilish_ili: int | None = None
    Ban_novu: str | None = None
    Reng: str | None = None
    Muherrikin_hecmi: str | None = None
    Muherrikin_gucu: str | None = None
    Yanacaq_novu: str | None = None
    Yurush: float | None = None
    Suretler_qutusu: str | None = None
    Oturucu: str | None = None
    Yeni: str | None = None
    Qiymet: float | None = None
    Extra_Info: str | None = None
    Seller_comment: str | None = None



@app.get("/cars")
def list_cars(limit: int = 50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cars LIMIT %s;", (limit,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


@app.get("/cars/{car_id}")
def get_car(car_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cars WHERE id = %s;", (car_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Car not found")
    return row


@app.post("/cars")
def create_car(car: CarCreate):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.callproc(
            "AddCar",
            [
                car.Sheher,
                car.Marka,
                car.Model,
                car.Buraxilish_ili,
                car.Ban_novu,
                car.Reng,
                car.Muherrikin_hecmi,
                car.Muherrikin_gucu,
                car.Yanacaq_novu,
                car.Yurush,
                car.Suretler_qutusu,
                car.Oturucu,
                car.Yeni,
                car.Qiymet,
                car.Extra_Info,
                car.Seller_comment,
            ],
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()
    return {"status": "ok"}


@app.put("/cars/{car_id}")
def update_car(car_id: int, car: CarUpdate):
    data = car.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No fields to update")

    set_clauses = []
    values = []

    for field, value in data.items():
        set_clauses.append(f"{field} = %s")
        values.append(value)

    values.append(car_id)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM cars WHERE id = %s;", (car_id,))
    exists = cursor.fetchone()
    if not exists:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Car not found")

    sql = f"UPDATE cars SET {', '.join(set_clauses)} WHERE id = %s;"
    cursor.execute(sql, values)
    conn.commit()

    cursor.close()
    conn.close()

    return {"status": "ok", "updated_fields": list(data.keys())}



@app.delete("/cars/{car_id}")
def delete_car(car_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM cars WHERE id = %s;", (car_id,))
    exists = cursor.fetchone()
    if not exists:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=404, detail="Car not found")

    cursor.execute("DELETE FROM cars WHERE id = %s;", (car_id,))
    conn.commit()

    cursor.close()
    conn.close()

    return {"status": "ok", "deleted_id": car_id}



@app.get("/logs")
def list_logs(limit: int = 50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM logs ORDER BY created_at DESC LIMIT %s;", (limit,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def detect_outliers(values: list[float]):
    values_sorted = sorted(values)
    q1, q2, q3 = statistics.quantiles(values_sorted, n=4)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return lower, upper


@app.get("/cars/analytics/outliers")
def get_outliers(metric: str = "price"):
    """
    metric:
      - "price"   -> Qiymet outliers
      - "mileage" -> Yurush outliers
      - "both"    -> hər ikisinə görə
    """
    if metric not in {"price", "mileage", "both"}:
        raise HTTPException(status_code=400, detail="metric must be 'price', 'mileage' or 'both'")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cars;")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    prices = [float(r["Qiymet"]) for r in rows if r["Qiymet"] is not None]
    mileages = [float(r["Yurush"]) for r in rows if r["Yurush"] is not None]

    price_lower = price_upper = None
    mileage_lower = mileage_upper = None

    if metric in {"price", "both"} and prices:
        price_lower, price_upper = detect_outliers(prices)

    if metric in {"mileage", "both"} and mileages:
        mileage_lower, mileage_upper = detect_outliers(mileages)

    outliers = []

    for r in rows:
        p = float(r["Qiymet"]) if r["Qiymet"] is not None else None
        m = float(r["Yurush"]) if r["Yurush"] is not None else None

        is_price_outlier = (
            metric in {"price", "both"}
            and p is not None
            and (p < price_lower or p > price_upper)
        )

        is_mileage_outlier = (
            metric in {"mileage", "both"}
            and m is not None
            and (m < mileage_lower or m > mileage_upper)
        )

        if is_price_outlier or is_mileage_outlier:
            outliers.append(r)

    # ---- BURADAN ETİBARƏN YENİ HİSSƏ: SIRALAMA + MIN/MAX ----

    sort_key_name = None

    if metric == "price":
        sort_key_name = "Qiymet"
    elif metric == "mileage":
        sort_key_name = "Yurush"
    else:  # "both"
        # default: price varsa price-a görə sırala, yoxdursa mileage
        sort_key_name = "Qiymet"

    if sort_key_name is not None and outliers:
        outliers.sort(
            key=lambda r: float(
                r[sort_key_name]
                if r[sort_key_name] is not None
                else 0.0
            )
        )

    min_outlier = outliers[0] if outliers else None
    max_outlier = outliers[-1] if outliers else None

    return {
        "metric": metric,
        "price_thresholds": {
            "lower": price_lower,
            "upper": price_upper,
        } if price_lower is not None else None,
        "mileage_thresholds": {
            "lower": mileage_lower,
            "upper": mileage_upper,
        } if mileage_lower is not None else None,
        "count": len(outliers),
        "min_outlier": min_outlier,
        "max_outlier": max_outlier,
        "items": outliers,
    }
