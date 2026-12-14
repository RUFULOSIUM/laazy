"""
Example: Building a pipeline with @lazyexec decorator.
Each function calls its parents – execute() runs the whole chain.

Execution order is DEMAND-DRIVEN (lazy): child starts first, pulls parents as needed.
Print order: render_report → fetch_posts → fetch_user → load_config
But logical dependency order: load_config → fetch_user → fetch_posts → render_report
"""
from laazy import lazyexec, toplevel, reset_all


@lazyexec
def load_config() -> dict:
    """Load configuration (no dependencies)."""
    print("🔧 load_config()")
    return {"api_key": "secret-123", "timeout": 30}


@lazyexec
def fetch_user() -> dict:
    """Fetch user data – depends on config."""
    print("👤 fetch_user()")
    cfg = load_config()
    return {"id": 42, "name": "Alice", "token": cfg["api_key"]}


@lazyexec
def fetch_posts() -> list[dict]:
    """Fetch posts – depends on user."""
    print("📝 fetch_posts()")
    u = fetch_user()
    return [
        {"id": 1, "user_id": u["id"], "title": "Hello World"},
        {"id": 2, "user_id": u["id"], "title": "Second Post"},
    ]


@lazyexec
def render_report() -> str:
    """Render final report – depends on posts."""
    print("📊 render_report()")
    p = fetch_posts()
    lines = [f"- {post['title']}" for post in p]
    return "Report:\n" + "\n".join(lines)


if __name__ == "__main__":
    # Entry point: just call execute() on the last node
    report = toplevel().execute()
    print("\n" + "=" * 40)
    print(report)
    print("=" * 40)
    
    # Second run WITHOUT reset - should use cache (no prints!)
    print("\n--- Second run (cached, no re-execution) ---")
    report2 = toplevel().execute()
    print(report2)
    
    # Third run WITH reset
    reset_all()
    print("\n--- Third run (after reset_all()) ---")
    report3 = toplevel().execute()
    print(report3)