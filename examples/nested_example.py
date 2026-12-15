"""
Nested E-commerce Analytics Pipeline

This example shows a realistic multi-stage pipeline where:

  • raw_orders      →  cleaned_orders  →  orders_by_region  →  regional_revenue
  • raw_orders      →  cleaned_orders  →  daily_sales       →  weekly_sales
  • product_catalog →  enriched_orders →  top_products      →  product_insights

It demonstrates:
  • Multi-level dependency chains (grandparents → parents → children)
  • Diamond patterns (shared dependencies executed once)
  • Memoization (nodes cache their result per execute() call)
  • nocache for volatile data (currency conversion rate)
  • Operators (+, *, /) on Node objects
  • Dict attribute access (u.customer.name)
  • Iteration and indexing over Node results
  • Tags for categorization (io, compute, report)
  • Recursive nodes with allow_recursion
"""

from laazy import lazyexec, toplevel, reset_all, nodes_with_tag, list_nodes


# ── Stage 1: Raw data sources (no dependencies) ──────────────────────────

@lazyexec(tags=("io", "raw"))
def raw_orders() -> list[dict]:
    """Simulate loading raw orders from a database."""
    print("📦 raw_orders() — loading from database")
    return [
        {"id": 1, "customer_id": 101, "region": "us-east",   "product_id": "p1", "qty": 2, "price": 29.99,  "status": "paid"},
        {"id": 2, "customer_id": 102, "region": "us-west",   "product_id": "p2", "qty": 1, "price": 49.99,  "status": "paid"},
        {"id": 3, "customer_id": 101, "region": "us-east",   "product_id": "p3", "qty": 3, "price": 19.99,  "status": "pending"},
        {"id": 4, "customer_id": 103, "region": "eu-west",   "product_id": "p1", "qty": 5, "price": 29.99,  "status": "paid"},
        {"id": 5, "customer_id": 102, "region": "us-west",   "product_id": "p2", "qty": 2, "price": 49.99,  "status": "paid"},
        {"id": 6, "customer_id": 104, "region": "eu-west",   "product_id": "p4", "qty": 1, "price": 99.99,  "status": "paid"},
        {"id": 7, "customer_id": 105, "region": "asia-pac",  "product_id": "p3", "qty": 4, "price": 19.99,  "status": "paid"},
        {"id": 8, "customer_id": 103, "region": "eu-west",   "product_id": "p5", "qty": 1, "price": 149.99, "status": "refunded"},
    ]


@lazyexec(tags=("io", "raw"))
def raw_customers() -> dict[int, dict]:
    """Simulate loading customer records keyed by customer_id."""
    print("👥 raw_customers() — loading from database")
    return {
        101: {"name": "Alice",   "tier": "gold",  "email": "alice@example.com"},
        102: {"name": "Bob",     "tier": "silver", "email": "bob@example.com"},
        103: {"name": "Carol",   "tier": "gold",  "email": "carol@example.com"},
        104: {"name": "Dave",    "tier": "bronze", "email": "dave@example.com"},
        105: {"name": "Eve",     "tier": "silver", "email": "eve@example.com"},
    }


@lazyexec(tags=("io", "raw"))
def product_catalog() -> dict[str, dict]:
    """Simulate loading product catalog keyed by product_id."""
    print("📋 product_catalog() — loading from catalog")
    return {
        "p1": {"name": "Widget",       "category": "gadgets", "cost": 10.00},
        "p2": {"name": "Gadget",       "category": "gadgets", "cost": 20.00},
        "p3": {"name": "Doodad",       "category": "gadgets", "cost": 5.00},
        "p4": {"name": "Thingamajig",  "category": "tools",   "cost": 40.00},
        "p5": {"name": "Whatchamacall","category": "tools",   "cost": 60.00},
    }


# ── Volatile source: currency conversion rate (nocache = always fresh) ──

@lazyexec(tags=("io", "volatile"), nocache=True)
def usd_to_eur_rate() -> float:
    """Simulate fetching a live exchange rate (always re-executed)."""
    print("💱 usd_to_eur_rate() — fetching live FX rate")
    return 0.92


# ── Stage 2: Cleaned / enriched data ─────────────────────────────────────

@lazyexec(tags=("compute", "clean"))
def cleaned_orders() -> list[dict]:
    """Filter to paid orders only, normalize fields."""
    print("🧹 cleaned_orders() — filtering paid orders")
    return [
        {**o, "line_total": o["qty"] * o["price"]}
        for o in raw_orders()
        if o["status"] == "paid"
    ]


@lazyexec(tags=("compute", "enrich"))
def enriched_orders() -> list[dict]:
    """Join orders with customer and product info."""
    print("🔗 enriched_orders() — joining customers + products")
    orders = cleaned_orders()
    customers = raw_customers()
    catalog = product_catalog()

    enriched = []
    for o in orders:
        cust = customers[o["customer_id"]]
        prod = catalog[o["product_id"]]
        enriched.append({
            **o,
            "customer_name": cust["name"],
            "customer_tier": cust["tier"],
            "product_name": prod["name"],
            "product_category": prod["category"],
            "margin": o["line_total"] - (o["qty"] * prod["cost"]),
        })
    return enriched


# ── Stage 3: Aggregations (diamond — both branch from cleaned_orders) ──

@lazyexec(tags=("compute", "aggregate"))
def orders_by_region() -> dict[str, list[dict]]:
    """Group enriched orders by region."""
    print("🗺️  orders_by_region() — grouping by region")
    result: dict[str, list[dict]] = {}
    for o in enriched_orders():
        result.setdefault(o["region"], []).append(o)
    return result


@lazyexec(tags=("compute", "aggregate"))
def daily_sales() -> dict[str, float]:
    """Total sales per day (using order id as proxy for day)."""
    print("📅 daily_sales() — aggregating by day")
    totals: dict[str, float] = {}
    for o in enriched_orders():
        day = f"day-{o['id'] % 3}"  # simulate dates
        totals[day] = totals.get(day, 0) + o["line_total"]
    return totals


# ── Stage 4: Revenue per region (depends on orders_by_region) ────────────

@lazyexec(tags=("compute", "revenue"))
def regional_revenue() -> dict[str, float]:
    """Total revenue per region (USD)."""
    print("💰 regional_revenue() — summing per region")
    return {
        region: sum(o["line_total"] for o in orders)
        for region, orders in orders_by_region().items()
    }


@lazyexec(tags=("compute", "revenue"))
def weekly_sales() -> float:
    """Total weekly sales (USD)."""
    print("📈 weekly_sales() — total weekly sales")
    return sum(daily_sales().values())


# ── Stage 5: Currency conversion (depends on revenue + FX rate) ──────────

@lazyexec(tags=("compute", "fx"))
def regional_revenue_eur() -> dict[str, float]:
    """Convert regional revenue to EUR (uses nocache FX rate)."""
    print("💶 regional_revenue_eur() — converting to EUR")
    rate = usd_to_eur_rate()
    return {
        region: revenue * rate
        for region, revenue in regional_revenue().items()
    }


# ── Stage 6: Top products (diamond — depends on enriched_orders) ─────────

@lazyexec(tags=("compute", "insights"))
def top_products() -> list[dict]:
    """Top 3 products by total line_total."""
    print("🏆 top_products() — ranking by revenue")
    product_sales: dict[str, float] = {}
    for o in enriched_orders():
        product_sales[o["product_name"]] = product_sales.get(o["product_name"], 0) + o["line_total"]
    ranked = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)
    return [
        {"name": name, "revenue": revenue}
        for name, revenue in ranked[:3]
    ]


# ── Stage 7: Recursive node — total margin across all orders ─────────────

@lazyexec(tags=("compute", "insights"), allow_recursion=True, max_recursion_depth=100)
def total_margin_recursive(idx: int = 0) -> float:
    """Recursively sum margins across all enriched orders (demo of recursion)."""
    orders = enriched_orders()
    if idx >= len(orders):
        return 0.0
    return orders[idx]["margin"] + total_margin_recursive(idx + 1)


# ── Stage 8: Final report ────────────────────────────────────────────────

@lazyexec(tags=("report", "final"))
def executive_report() -> str:
    """The final executive summary — ties everything together."""
    print("📄 executive_report() — assembling final report")
    eur = regional_revenue_eur()
    top = top_products()
    margin = total_margin_recursive()

    lines = [
        "=" * 50,
        "E-COMMERCE EXECUTIVE REPORT",
        "=" * 50,
        f"Total Weekly Sales: ${weekly_sales():,.2f}",
        f"Total Margin: ${margin:,.2f}",
        "",
        "Regional Revenue (USD → EUR):",
    ]
    for region, usd in regional_revenue().items():
        lines.append(f"  {region:12s}: ${usd:>8,.2f} USD → €{eur[region]:>8,.2f} EUR")
    lines.append("")
    lines.append("Top Products:")
    for p in top_products():
        lines.append(f"  {p['name']:20s}: ${p['revenue']:>8,.2f}")
    lines.append("=" * 50)
    return "\n".join(lines)


if __name__ == "__main__":
    print("\n" + "🚀 Running nested e-commerce analytics pipeline\n")

    report = toplevel().execute()
    print("\n" + report)

    print("\n" + "─" * 50)
    print("🔁 Second run (cached — no re-execution):")
    print("─" * 50)
    report2 = toplevel().execute()
    print(report2)

    print("\n" + "─" * 50)
    print("🔄 After reset_all() — fresh execution:")
    print("─" * 50)
    reset_all()
    report3 = toplevel().execute()
    print(report3)

    print("\n" + "─" * 50)
    print("🏷️  Nodes tagged 'io':")
    print("─" * 50)
    for n in nodes_with_tag("io"):
        print(f"  • {n.name}")

    print("\n" + "─" * 50)
    print("🏷️  All registered nodes:")
    print("─" * 50)
    for n in list_nodes():
        print(f"  • {n.name}  (tags: {n.tags})")