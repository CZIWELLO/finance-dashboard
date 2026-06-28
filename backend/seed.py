from database import init_db, SessionLocal, Transaction
from datetime import date, timedelta

SAMPLES = [
    ("income",  3500.00, "Salary",       "Monthly salary",       0),
    ("expense",   85.00, "Food",          "Grocery run",          2),
    ("expense",   12.99, "Subscriptions", "Streaming service",    5),
    ("expense",  200.00, "Rent",          "Utilities portion",   10),
    ("income",   250.00, "Freelance",     "Side project invoice", 12),
    ("expense",   45.50, "Food",          "Restaurant dinner",   14),
    ("expense",   60.00, "Transport",     "Monthly transit pass", 16),
]

if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    today = date.today()
    for type_, amount, category, description, days_ago in SAMPLES:
        tx = Transaction(
            date=today - timedelta(days=days_ago),
            amount=amount,
            category=category,
            description=description,
            type=type_,
        )
        db.add(tx)
    db.commit()
    db.close()
    print(f"Seeded {len(SAMPLES)} transactions.")
