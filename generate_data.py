"""
Generate synthetic TikTok Shop e-commerce data and store in SQLite.
~50K orders across 6 months with realistic seasonality and distributions.
"""

import sqlite3
import numpy as np
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "tiktok_shop.db")

np.random.seed(42)

CATEGORIES = ["Electronics", "Fashion", "Beauty", "Home & Garden", "Sports", "Food & Beverage", "Toys", "Health"]
REGIONS = ["US-West", "US-East", "US-South", "US-Midwest"]

CREATOR_FIRST = ["Emma", "Liam", "Olivia", "Noah", "Ava", "James", "Sophia", "Lucas",
                 "Mia", "Mason", "Isabella", "Ethan", "Charlotte", "Logan", "Amelia",
                 "Aiden", "Harper", "Elijah", "Evelyn", "Alexander", "Luna", "Daniel",
                 "Chloe", "Jack", "Lily", "Owen", "Zoe", "Ryan", "Aria", "Nathan",
                 "Riley", "Leo", "Nora", "Caleb", "Ella", "Dylan", "Hazel", "Luke",
                 "Scarlett", "Henry", "Grace", "Wyatt", "Stella", "Sebastian", "Violet",
                 "Gabriel", "Aurora", "Carter", "Penelope", "Jayden"]

MERCHANT_NAMES = ["TechVault", "StyleHive", "GlowUp Beauty", "HomeNest", "FitGear Pro",
                  "SnackCrate", "ToyBox", "WellnessHub", "UrbanThreads", "GadgetWorld",
                  "ChicCloset", "NaturGlow", "CozyCorner", "ActiveLife", "TasteBud",
                  "PlayZone", "VitalCare", "DigitalDen", "ModaStile", "PureBloom",
                  "CasaVida", "SportEdge", "FlavorFusion", "KiddoJoy", "MediPlus",
                  "ByteShop", "TrendWear", "SkinElite", "DwellWell", "PeakFit"]

PRODUCT_TEMPLATES = {
    "Electronics": ["Wireless Earbuds", "Phone Case", "USB-C Hub", "Ring Light", "Portable Charger",
                    "Bluetooth Speaker", "Webcam HD", "LED Strip Lights", "Smart Watch Band", "Mic Kit"],
    "Fashion": ["Crop Top", "Cargo Pants", "Sneakers", "Crossbody Bag", "Sunglasses",
                "Hoodie", "Maxi Dress", "Denim Jacket", "Bucket Hat", "Joggers"],
    "Beauty": ["Lip Gloss Set", "Vitamin C Serum", "Mascara", "Face Roller", "Setting Spray",
               "Eyeshadow Palette", "Hair Oil", "Sheet Masks Pack", "Blush Stick", "Brow Gel"],
    "Home & Garden": ["Scented Candle", "Throw Blanket", "Plant Pot Set", "Wall Art", "Organizer Bins",
                      "Fairy Lights", "Coaster Set", "Diffuser", "Pillow Covers", "Desk Lamp"],
    "Sports": ["Yoga Mat", "Resistance Bands", "Water Bottle", "Gym Gloves", "Jump Rope",
               "Foam Roller", "Ankle Weights", "Sports Towel", "Grip Socks", "Shaker Bottle"],
    "Food & Beverage": ["Protein Bars Box", "Matcha Powder", "Hot Sauce Set", "Snack Mix", "Coffee Beans",
                        "Gummy Vitamins", "Trail Mix", "Energy Drink Pack", "Honey Jar", "Spice Kit"],
    "Toys": ["Building Blocks", "Plush Toy", "Puzzle Set", "RC Car", "Art Kit",
             "Board Game", "Slime Kit", "Action Figure", "Card Game", "Bubble Machine"],
    "Health": ["Multivitamins", "Melatonin Gummies", "First Aid Kit", "Pulse Oximeter", "Heating Pad",
               "Eye Drops", "Probiotics", "Band-Aids Pack", "Thermometer", "Ice Pack Set"],
}

PRICE_RANGES = {
    "Electronics": (15, 80),
    "Fashion": (12, 65),
    "Beauty": (8, 45),
    "Home & Garden": (10, 55),
    "Sports": (8, 40),
    "Food & Beverage": (10, 35),
    "Toys": (8, 45),
    "Health": (7, 30),
}

START_DATE = datetime(2025, 11, 1)
END_DATE = datetime(2026, 4, 14)
NUM_DAYS = (END_DATE - START_DATE).days


def create_schema(conn):
    conn.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS creators;
        DROP TABLE IF EXISTS merchants;
        DROP TABLE IF EXISTS daily_traffic;

        CREATE TABLE creators (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            follower_count INTEGER NOT NULL,
            category TEXT NOT NULL,
            join_date DATE NOT NULL
        );

        CREATE TABLE merchants (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            join_date DATE NOT NULL,
            region TEXT NOT NULL
        );

        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            merchant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            listed_date DATE NOT NULL,
            FOREIGN KEY (merchant_id) REFERENCES merchants(id)
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            product_id INTEGER NOT NULL,
            creator_id INTEGER,
            customer_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            order_date DATE NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id),
            FOREIGN KEY (creator_id) REFERENCES creators(id)
        );

        CREATE TABLE daily_traffic (
            date DATE PRIMARY KEY,
            page_views INTEGER NOT NULL,
            unique_visitors INTEGER NOT NULL,
            sessions INTEGER NOT NULL
        );
    """)


def generate_creators(conn):
    creators = []
    for i in range(50):
        name = CREATOR_FIRST[i]
        followers = int(np.random.lognormal(mean=11, sigma=1.5))
        followers = max(5000, min(followers, 10_000_000))
        category = CATEGORIES[i % len(CATEGORIES)]
        join_date = START_DATE - timedelta(days=int(np.random.uniform(30, 365)))
        creators.append((i + 1, name, followers, category, join_date.strftime("%Y-%m-%d")))

    conn.executemany("INSERT INTO creators VALUES (?, ?, ?, ?, ?)", creators)
    return creators


def generate_merchants(conn):
    merchants = []
    for i, name in enumerate(MERCHANT_NAMES):
        category = CATEGORIES[i % len(CATEGORIES)]
        join_date = START_DATE - timedelta(days=int(np.random.uniform(60, 500)))
        region = REGIONS[i % len(REGIONS)]
        merchants.append((i + 1, name, category, join_date.strftime("%Y-%m-%d"), region))

    conn.executemany("INSERT INTO merchants VALUES (?, ?, ?, ?, ?)", merchants)
    return merchants


def generate_products(conn, merchants):
    products = []
    pid = 1
    for m_id, _, m_cat, _, _ in merchants:
        templates = PRODUCT_TEMPLATES[m_cat]
        num_products = np.random.randint(3, 8)
        chosen = np.random.choice(templates, size=num_products, replace=False)
        for pname in chosen:
            lo, hi = PRICE_RANGES[m_cat]
            price = round(np.random.uniform(lo, hi), 2)
            listed = START_DATE - timedelta(days=int(np.random.uniform(0, 180)))
            products.append((pid, m_id, pname, m_cat, price, listed.strftime("%Y-%m-%d")))
            pid += 1

    conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", products)
    return products


def seasonal_multiplier(date):
    """Returns a multiplier for order volume based on date."""
    m = 1.0
    # Black Friday / Cyber Monday week (late Nov)
    if date.month == 11 and date.day >= 25:
        m *= 2.5
    # Holiday season (Dec)
    elif date.month == 12 and date.day <= 25:
        m *= 2.0
    elif date.month == 12 and date.day > 25:
        m *= 1.3
    # New Year dip
    elif date.month == 1 and date.day <= 7:
        m *= 0.7
    # Valentine's Day
    elif date.month == 2 and 10 <= date.day <= 14:
        m *= 1.6
    # General uptrend over time (growth)
    days_in = (date - START_DATE).days
    m *= 1.0 + 0.15 * (days_in / NUM_DAYS)
    # Weekend boost
    if date.weekday() >= 5:
        m *= 1.15
    return m


def generate_orders(conn, products, creators):
    product_ids = [p[0] for p in products]
    product_prices = {p[0]: p[4] for p in products}
    product_cats = {p[0]: p[3] for p in products}
    creator_ids = [c[0] for c in creators]
    creator_cats = {c[0]: c[3] for c in creators}

    # Weight products by inverse price (cheaper products sell more)
    prices_arr = np.array([product_prices[pid] for pid in product_ids])
    product_weights = 1.0 / prices_arr
    product_weights /= product_weights.sum()

    orders = []
    oid = 1
    customer_counter = 1

    for day_offset in range(NUM_DAYS):
        date = START_DATE + timedelta(days=day_offset)
        multiplier = seasonal_multiplier(date)
        base_orders = np.random.poisson(lam=300)
        n_orders = max(10, int(base_orders * multiplier))

        chosen_products = np.random.choice(product_ids, size=n_orders, p=product_weights)

        for prod_id in chosen_products:
            # ~40% of orders are creator-driven
            creator_id = None
            if np.random.random() < 0.4:
                matching = [c for c in creator_ids if creator_cats[c] == product_cats[prod_id]]
                if matching:
                    creator_id = int(np.random.choice(matching))
                else:
                    creator_id = int(np.random.choice(creator_ids))

            qty = int(np.random.choice([1, 1, 1, 1, 2, 2, 3], p=[0.55, 0.1, 0.05, 0.05, 0.15, 0.05, 0.05]))
            total = round(product_prices[prod_id] * qty, 2)

            status_roll = np.random.random()
            if status_roll < 0.85:
                status = "completed"
            elif status_roll < 0.93:
                status = "cancelled"
            else:
                status = "refunded"

            customer_id = customer_counter
            customer_counter += 1

            orders.append((oid, int(prod_id), creator_id, customer_id, qty, total,
                           date.strftime("%Y-%m-%d"), status))
            oid += 1

            if oid % 10000 == 0:
                conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", orders)
                orders = []

    if orders:
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", orders)

    return oid - 1


def generate_traffic(conn):
    rows = []
    for day_offset in range(NUM_DAYS):
        date = START_DATE + timedelta(days=day_offset)
        mult = seasonal_multiplier(date)
        page_views = int(np.random.poisson(50000) * mult)
        unique_visitors = int(page_views * np.random.uniform(0.35, 0.50))
        sessions = int(unique_visitors * np.random.uniform(1.1, 1.4))
        rows.append((date.strftime("%Y-%m-%d"), page_views, unique_visitors, sessions))

    conn.executemany("INSERT INTO daily_traffic VALUES (?, ?, ?, ?)", rows)


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    print("Creating schema...")
    create_schema(conn)

    print("Generating creators...")
    creators = generate_creators(conn)
    print(f"  -> {len(creators)} creators")

    print("Generating merchants...")
    merchants = generate_merchants(conn)
    print(f"  -> {len(merchants)} merchants")

    print("Generating products...")
    products = generate_products(conn, merchants)
    print(f"  -> {len(products)} products")

    print("Generating orders...")
    n_orders = generate_orders(conn, products, creators)
    print(f"  -> {n_orders} orders")

    print("Generating daily traffic...")
    generate_traffic(conn)
    print(f"  -> {NUM_DAYS} days of traffic data")

    conn.commit()
    conn.close()
    print(f"\nDone! Database saved to {DB_PATH}")


if __name__ == "__main__":
    main()
