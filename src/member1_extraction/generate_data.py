"""Member 1: reproducible sample data with deliberate quality problems.

Run: python -m src.member1_extraction.generate_data
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "data" / "source"

PLACES = [("Hyderabad", "South"), ("Bengaluru", "South"), ("Chennai", "South"),
          ("Mumbai", "West"), ("Pune", "West"), ("Delhi", "North"),
          ("Jaipur", "North"), ("Kolkata", "East")]
FIRST = ["Aarav", "Diya", "Kabir", "Ananya", "Rohan", "Meera", "Vikram", "Sara", "Arjun", "Nisha"]
LAST = ["Sharma", "Reddy", "Iyer", "Khan"]
CATALOGUE = {
    "Electronics": ["Earbuds", "Smart Watch", "Power Bank", "Speaker", "Keyboard", "Mouse", "Webcam"],
    "Grocery": ["Basmati Rice 5kg", "Olive Oil 1L", "Green Tea", "Almonds 500g", "Coffee 250g", "Honey", "Oats 1kg"],
    "Clothing": ["T-Shirt", "Jeans", "Kurta", "Jacket", "Socks Pack", "Scarf", "Cap"],
    "Home": ["Table Lamp", "Bedsheet", "Cookware Set", "Water Bottle", "Wall Clock", "Cushion", "Storage Box"],
    "Sports": ["Yoga Mat", "Cricket Bat", "Football", "Dumbbells", "Skipping Rope", "Racket", "Gym Bag"],
}


def write(name: str, header: list, rows: list) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(42)
    customers = []
    for i in range(1, 41):
        first, last = FIRST[i % 10], LAST[i % 4]
        city = PLACES[i % 8][0]
        # a few untidy values for the transformation stage to clean
        city = f"  {city.upper()} " if i % 9 == 0 else city.lower() if i % 7 == 0 else city
        customers.append([f"C{i:03d}", f"{first} {last}", f"{first}.{last}{i}@example.com".lower(),
                          city, date(2025, 1, 1) + timedelta(days=i * 11)])
    write("customers.csv", ["customer_id", "customer_name", "email", "city", "registration_date"], customers)

    products = []
    for category, names in CATALOGUE.items():
        for item in names:
            i = len(products) + 1
            label = category.upper() if i % 6 == 0 else f" {category.lower()} " if i % 11 == 0 else category
            products.append([f"P{i:03d}", item, label, rng.randrange(199, 3999, 50),
                             "N" if i in (33, 35) else "Y"])
    write("products.csv", ["product_id", "product_name", "category", "standard_price", "active_flag"], products)

    stores = []
    for i in range(1, 33):
        city, region = PLACES[(i - 1) % 8]
        channel = ["Store", "Website Hub", "App Hub", "Outlet"][(i - 1) // 8]
        stores.append([f"S{i:03d}", f"NovaMart {city} {channel}", city, region])
    write("stores.csv", ["store_id", "store_name", "city", "region"], stores)

    header = ["order_id", "order_date", "customer_id", "product_id",
              "quantity", "unit_price", "discount", "store_id"]

    def order(number: int, start: date) -> list:
        product = products[rng.randrange(32)]
        quantity = rng.randint(1, 5)
        return [f"ORD{number:04d}", str(start + timedelta(days=rng.randrange(7))),
                f"C{rng.randint(1, 40):03d}", product[0], quantity, product[3],
                rng.choice([0, 0, 25, 50, 100]), f"S{rng.randint(1, 32):03d}"]

    batch1 = [order(1000 + i, date(2026, 12, 1)) for i in range(1, 61)]
    batch1[5][4] = "three"            # wrong data type
    batch1[11][3] = "P999"            # unknown product
    batch1[17][3] = "P033"            # inactive product
    batch1[23][1] = "31-02-2026"      # invalid date
    batch1[29][2] = "C999"            # unknown customer
    batch1[35][4] = -2                # negative quantity
    batch1[41][5] = 0                 # zero price
    batch1[47][6] = 999999            # discount above gross
    batch1[53][7] = ""                # missing store
    batch1.append(list(batch1[0]))    # duplicate order
    write("sales_orders.csv", header, batch1)

    repeated = [list(batch1[i]) for i in (0, 1, 2, 3, 4, 6, 7, 8)]
    repeated[1][4] = int(repeated[1][4]) + 1   # a correction to an already loaded order
    batch2 = repeated + [order(2000 + i, date(2026, 12, 8)) for i in range(1, 29)]
    batch2[12][1] = "2026/12/10"
    batch2[18][6] = -10
    write("sales_orders_batch2.csv", header, batch2)
    print(f"Sample data written to {OUT}")


if __name__ == "__main__":
    main()
