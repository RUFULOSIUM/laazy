"""
Advanced features: nocache, allow_recursion, max_recursion_depth, tags.
"""
from laazy import lazyexec, toplevel, reset_all, get_node, nodes_with_tag


# --- nocache: disable memoization for this node ---
# Note: nocache on a leaf node only affects that node.
# To force full re-execution on every call, all nodes in the chain need nocache=True.
call_count = 0

@lazyexec(nocache=True)
def random_value() -> int:
    """Always generates a new value (simulated)."""
    global call_count
    call_count += 1
    return call_count * 10

@lazyexec(nocache=True)  # nocache here forces uses_random to re-execute every call
def uses_random() -> int:
    return random_value() + random_value()

print("=== nocache ===")
print("First uses_random():", uses_random())   # random_value called twice → 10+20=30
print("Second uses_random():", uses_random())  # random_value called twice again → 30+40=70
print("call_count:", call_count)               # 4 total calls


# --- allow_recursion + max_recursion_depth: cycle handling ---
@lazyexec(allow_recursion=True, max_recursion_depth=10)
def ping() -> int:
    return pong() + 1

@lazyexec(allow_recursion=True, max_recursion_depth=10)
def pong() -> int:
    return ping() + 1

print("\n=== allow_recursion with max_depth ===")
try:
    print(ping())
except RecursionError as e:
    print("Stopped at max depth:", e)


# --- tags: categorize and filter nodes ---
@lazyexec(tags=("io", "network"))
def fetch_from_api() -> dict:
    return {"data": "api_response"}

@lazyexec(tags=("io", "database"))
def query_db() -> list:
    return [1, 2, 3]

@lazyexec(tags=("compute",))
def process_data() -> str:
    api = fetch_from_api()
    db = query_db()
    return f"processed: {api['data']} + {db}"

print("\n=== tags ===")
print("io nodes:", [n.name for n in nodes_with_tag("io")])
print("compute nodes:", [n.name for n in nodes_with_tag("compute")])

# Get specific node by name
node = get_node("fetch_from_api")
print(f"Node 'fetch_from_api' tags: {node.tags}")


# --- Custom name ---
@lazyexec(name="my_custom_name")
def original_function_name() -> str:
    return "hello"

print("\n=== Custom name ===")
node = get_node("my_custom_name")
print(f"Registered as: {node.name}")
print(f"Direct call: {original_function_name()}")


# --- Reset all ---
reset_all()
print("\n=== After reset_all() ===")
print("uses_random():", uses_random())  # Fresh execution