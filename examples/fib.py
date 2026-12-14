"""
Fibonacci with laazy - demonstrating different approaches.

Note: laazy uses Python's call stack for DAG execution. Deep chains 
will hit Python's recursion limit (~1000 by default). Use 
sys.setrecursionlimit() for deeper recursion.
"""
from laazy import lazyexec, reset_all
import time
import sys


# ============================================================
# Approach 1: Recursive with allow_recursion (works up to ~1000+)
# ============================================================

print("=== Recursive fib with allow_recursion ===")

@lazyexec(allow_recursion=True, max_recursion_depth=2000)
def fib_recursive(n: int) -> int:
    if n <= 1:
        return n
    return fib_recursive(n-1) + fib_recursive(n-2)

# Increase Python's recursion limit for this demo
sys.setrecursionlimit(3000)

for n in [10, 20, 30, 35, 100, 200, 500]:
    reset_all()
    start_time = time.time()
    result = fib_recursive(n)
    end_time = time.time()
    print(f"fib({n}) = {result}")
    print(f"  Computed in {end_time - start_time:.4f} seconds")


# ============================================================
# Approach 2: Compare with naive Python (no caching)
# ============================================================

print("\n=== Naive Python recursive (no caching) ===")

def fib_naive(n: int) -> int:
    if n <= 1:
        return n
    return fib_naive(n-1) + fib_naive(n-2)

for n in [10, 20, 25]:
    start_time = time.time()
    result = fib_naive(n)
    end_time = time.time()
    print(f"fib_naive({n}) = {result}, computed in {end_time - start_time:.4f} seconds")


# ============================================================
# Approach 3: Parameterized with nocache (always recomputes)
# ============================================================

print("\n=== Parameterized with nocache ===")

call_count = 0

@lazyexec(nocache=True)
def fib_nocache(n: int) -> int:
    global call_count
    call_count += 1
    if n <= 1:
        return n
    return fib_nocache(n-1) + fib_nocache(n-2)

reset_all()
print(f"fib_nocache(10) = {fib_nocache(10)}, calls = {call_count}")
call_count = 0
print(f"fib_nocache(10) = {fib_nocache(10)}, calls = {call_count}")  # Recomputes fully


# ============================================================
# Summary
# ============================================================

print("\n=== Summary ===")
print("✓ Recursive fib with allow_recursion works up to Python's recursion limit")
print("✓ Use sys.setrecursionlimit(3000) for deeper chains (e.g., fib(500))")
print("✓ Memoization makes fib(500) instant (~0.001s) vs exponential without")
print("✓ nocache=True forces recomputation on every call")
print("✓ max_recursion_depth limits the logical recursion depth (not Python's)")