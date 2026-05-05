"""Generate a realistic sample CSV (`data/sample_orders.csv`).

300 rows of fake e-commerce orders covering every column type used by
the operations and viz registry:

  - order_id          int      (sortable)
  - order_date        date     (timeline x-axis)
  - customer_name     text     (filter contains, free text)
  - product_category  string   (bar top-N, group-by, heatmap)
  - region            string   (heatmap, group-by)
  - country           string   (group-by)
  - city              string   (group-by, top-N)
  - price             float    (histogram, scatter, filter range)
  - quantity          int      (histogram, scatter)
  - discount_pct      float    (~18% nulls — exercises filter null/not-null)
  - rating            int      (histogram, group-by mean)
  - payment_method    string   (bar top-N)
  - shipped           bool     (categorical filter)
  - latitude          float    (map)
  - longitude         float    (map)

Run: `python scripts/gen_sample.py`
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

OUT = Path(__file__).resolve().parent.parent / "data" / "sample_orders.csv"

# (city, country, region, lat, lon)
CITIES = [
    ("New York",     "USA",         "North America",  40.7128,  -74.0060),
    ("Los Angeles",  "USA",         "North America",  34.0522, -118.2437),
    ("Chicago",      "USA",         "North America",  41.8781,  -87.6298),
    ("Toronto",      "Canada",      "North America",  43.6532,  -79.3832),
    ("Mexico City",  "Mexico",      "North America",  19.4326,  -99.1332),
    ("São Paulo",    "Brazil",      "South America", -23.5505,  -46.6333),
    ("Buenos Aires", "Argentina",   "South America", -34.6037,  -58.3816),
    ("London",       "UK",          "Europe",         51.5074,   -0.1278),
    ("Paris",        "France",      "Europe",         48.8566,    2.3522),
    ("Berlin",       "Germany",     "Europe",         52.5200,   13.4050),
    ("Madrid",       "Spain",       "Europe",         40.4168,   -3.7038),
    ("Rome",         "Italy",       "Europe",         41.9028,   12.4964),
    ("Tokyo",        "Japan",       "Asia",           35.6762,  139.6503),
    ("Singapore",    "Singapore",   "Asia",            1.3521,  103.8198),
    ("Mumbai",       "India",       "Asia",           19.0760,   72.8777),
    ("Dubai",        "UAE",         "Asia",           25.2048,   55.2708),
    ("Sydney",       "Australia",   "Oceania",       -33.8688,  151.2093),
    ("Auckland",     "New Zealand", "Oceania",       -36.8485,  174.7633),
]

CATEGORIES = ["Electronics", "Clothing", "Books", "Home", "Food", "Sports", "Beauty"]

PRICE_BASE = {
    "Electronics": 350, "Clothing": 80, "Books": 25, "Home": 120,
    "Food": 40, "Sports": 150, "Beauty": 60,
}

PAYMENTS = ["card", "paypal", "cash", "transfer"]

FIRST_NAMES = [
    "Alice", "Bob", "Carol", "David", "Emma", "Frank", "Grace", "Hugo",
    "Ivy", "Jack", "Kate", "Liam", "Mia", "Noah", "Olivia", "Paul",
    "Quinn", "Ruby", "Sam", "Tina", "Uma", "Victor", "Wendy", "Xavier",
    "Yui", "Zach",
]
LAST_NAMES = [
    "Smith", "Jones", "Garcia", "Mueller", "Rossi", "Tanaka", "Nguyen",
    "Silva", "Kowalski", "Chen", "Patel", "Khan", "Andersson", "Sato",
    "Romano", "Fernandez", "Hassan", "Schmidt", "Park", "Larsson",
]

START = date(2024, 1, 1)
END = date(2024, 12, 31)
DAYS = (END - START).days
N_ROWS = 300


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "order_id", "order_date", "customer_name",
            "product_category", "region", "country", "city",
            "price", "quantity", "discount_pct", "rating",
            "payment_method", "shipped",
            "latitude", "longitude",
        ])
        for i in range(1, N_ROWS + 1):
            city, country, region, lat, lon = random.choice(CITIES)
            first = random.choice(FIRST_NAMES)
            last = random.choice(LAST_NAMES)
            cat = random.choice(CATEGORIES)
            price = round(PRICE_BASE[cat] * random.uniform(0.4, 2.0), 2)
            qty = random.randint(1, 5)
            disc = (
                ""
                if random.random() < 0.18
                else round(
                    random.choice([5, 10, 15, 20, 25]) + random.uniform(-2, 2), 2
                )
            )
            rating = random.choices([1, 2, 3, 4, 5], weights=[1, 2, 4, 8, 5])[0]
            pay = random.choice(PAYMENTS)
            shipped = "true" if random.random() < 0.85 else "false"
            d = START + timedelta(days=random.randint(0, DAYS))
            lat_j = round(lat + random.uniform(-0.3, 0.3), 4)
            lon_j = round(lon + random.uniform(-0.3, 0.3), 4)
            w.writerow([
                i, d.isoformat(), f"{first} {last}",
                cat, region, country, city,
                price, qty, disc, rating,
                pay, shipped,
                lat_j, lon_j,
            ])
    print(f"wrote {OUT} ({N_ROWS} rows)")


if __name__ == "__main__":
    main()
