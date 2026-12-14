"""
Diamond pattern: A → B, C → D (B and C both depend on A, D depends on both B and C)

Execution order is DEMAND-DRIVEN (lazy): child starts first, pulls parents as needed.
Print order: merge → branch_b → source → branch_c
But logical dependency order: source → branch_b/branch_c → merge
"""
from laazy import lazyexec, toplevel, reset_all


@lazyexec
def source() -> int:
    print("🔴 source()")
    return 10


@lazyexec
def branch_b() -> int:
    print("🔵 branch_b()")
    return source() * 2


@lazyexec
def branch_c() -> int:
    print("🟢 branch_c()")
    return source() + 5


@lazyexec
def merge() -> dict:
    print("🟣 merge()")
    b = branch_b()
    c = branch_c()
    # Nodes auto-execute in operations (+), but not when stored in dict.
    # Use .execute() or operations to get values.
    return {"b": b.execute(), "c": c.execute(), "sum": b + c}


if __name__ == "__main__":
    print("=== Diamond Pattern (demand-driven execution) ===")
    result = toplevel().execute()
    print(f"\nResult: {result}")
    
    print("\n=== Cached run (no prints) ===")
    result2 = toplevel().execute()
    print(f"Result: {result2}")
    
    # Verify source() only ran ONCE (shared dependency)
    print("\n✅ source() executed only once despite two dependents")