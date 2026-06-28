RULES: list[tuple[str, list[str]]] = [
    ("Food",      ["restaurant", "cafe", "coffee", "food", "pizza", "uber eats",
                   "doordash", "deliveroo", "grocery", "supermarket", "lunch",
                   "dinner", "breakfast", "bakery", "bar", "pub", "sushi", "burger"]),
    ("Transport", ["uber", "lyft", "taxi", "bus", "metro", "subway", "train",
                   "fuel", "petrol", "gas station", "parking", "toll", "airline",
                   "flight", "bolt", "lime", "scooter"]),
    ("Shopping",  ["amazon", "ebay", "etsy", "shop", "store", "mall", "clothing",
                   "shoes", "electronics", "apple", "ikea", "zara", "h&m"]),
    ("Bills",     ["electric", "water", "internet", "broadband", "phone", "mobile",
                   "insurance", "rent", "mortgage", "subscription", "netflix",
                   "spotify", "hulu", "disney", "utility", "council tax"]),
    ("Salary",    ["salary", "payroll", "wage", "paycheck", "direct deposit",
                   "freelance", "invoice", "payment received", "transfer in"]),
]


def categorize(description: str) -> str:
    text = description.lower()
    for category, keywords in RULES:
        if any(kw in text for kw in keywords):
            return category
    return "Other"
