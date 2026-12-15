# laazy

**Lazy DAG execution for Python** – Decorate functions with `@lazyexec`, declare dependencies by calling them, execute the whole chain with `toplevel().execute()`.

```python
from laazy import lazyexec, toplevel

@lazyexec
def load_config() -> dict:
    return {"api_key": "secret-123"}

@lazyexec
def fetch_user() -> dict:
    cfg = load_config()           # ← dependency declared by calling
    return {"id": 42, "token": cfg["api_key"]}

@lazyexec
def render_report() -> str:
    user = fetch_user()
    return f"User {user['id']} authenticated"

# One call runs the entire dependency graph (parents first)
result = toplevel().execute()
print(result)  # "User 42 authenticated"
```

## Installation

```bash
pip install -e .
```

Or from source:
```bash
git clone <repo>
cd laazy
pip install -e .
```

## Quick Start

```python
from laazy import lazyexec, toplevel, reset_all

@lazyexec
def a() -> int:
    print("a()")
    return 1

@lazyexec
def b() -> int:
    print("b()")
    return a() + 2   # calls a() → declares dependency

@lazyexec
def c() -> int:
    print("c()")
    return b() * 3   # calls b() → declares dependency

# Direct call: executes full DAG automatically, returns value
print(c())           # prints a(), b(), c() then 9

# Re-run uses cached results (no re-execution)
print(c())           # prints 9 immediately

# Fresh run
reset_all()
print(c())           # prints a(), b(), c() then 9

# Or explicit graph execution:
print(toplevel().execute())  # same as c()
```

## Core Concepts

### `@lazyexec` Decorator

Transforms a function into a **lazy node**. The function body can call other `@lazyexec` functions – each call declares a **dependency edge**.

```python
@lazyexec
def my_node() -> ReturnType:
    # Call other nodes to declare dependencies
    dep_result = other_node()
    return process(dep_result)
```

- **No arguments** – nodes take no parameters; dependencies are resolved by calling them inside the function
- **Return type hint** – used for documentation/introspection (`outputs` metadata)
- **Idempotent** – multiple calls to the same node function return the same `Node` instance
- **Can be used as `@lazyexec` or `@lazyexec()`** – both work

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `allow_recursion` | `bool` | `False` | Allow recursive/cyclic calls (cycles normally raise `RecursionError`) |
| `nocache` | `bool` | `False` | Disable memoization – node re-executes on every call |
| `max_recursion_depth` | `int` | `1000` | Maximum call stack depth before raising `RecursionError` |
| `name` | `str \| None` | `None` | Custom name for the node (default: function name) |
| `tags` | `tuple[str, ...]` | `()` | Tags for categorization/filtering |

```python
# Disable caching for volatile data
@lazyexec(nocache=True)
def current_time() -> float:
    return time.time()

# Allow cycles with depth limit
@lazyexec(allow_recursion=True, max_recursion_depth=10)
def ping() -> int:
    return pong() + 1

@lazyexec(allow_recursion=True, max_recursion_depth=10)
def pong() -> int:
    return ping() + 1

# Tag nodes for organization
@lazyexec(tags=("io", "network"))
def fetch_api() -> dict: ...

@lazyexec(tags=("compute",))
def process() -> str: ...

# Custom name (useful for lambdas or dynamic creation)
@lazyexec(name="my_node")
def _internal() -> int: ...
```

### `toplevel()`

Returns the **most recently defined node** as the entry point. Call `.execute()` to run the full DAG.

```python
result = toplevel().execute()
```

### Execution Model

```
Definition order:    a → b → c → d
                     ↑    ↑
                     └────┘ (d depends on b and c)

Execution order:     a → b → c → d
                     (topological, parents first)
```

- **Topological sort** – parents execute before children automatically
- **Shared dependencies** – diamond patterns execute shared parents only once
- **Memoization** – each node computes once per `execute()` call; subsequent accesses return cached value
- **Reset** – `reset_all()` clears all caches for a fresh run

### Node as Value

A `Node` behaves like its computed result (implicit execution):

```python
@lazyexec
def numbers() -> list[int]:
    return [1, 2, 3]

@lazyexec
def doubled() -> list[int]:
    return [n * 2 for n in numbers()]  # iterates over Node → triggers execution

# Operators work transparently
@lazyexec
def sum_all() -> int:
    return sum(doubled())  # sum() iterates → triggers execution

# Arithmetic
@lazyexec
def add() -> int:
    return numbers() + doubled()  # Node + Node → executes both, adds results

# Comparison
@lazyexec
def check() -> bool:
    return numbers() == [1, 2, 3]  # Node == list → executes, compares

# Attribute access
@lazyexec
def user() -> dict:
    return {"name": "Alice", "age": 30}

@lazyexec
def greet() -> str:
    u = user()
    return f"Hello {u.name}"  # u.name → executes user(), accesses .name
```

Supported operators: `+ - * / // % **`, `== != < <= > >=`, `in`, `len()`, `bool()`, iteration, indexing, attribute access.

### Dual Calling Behavior

A `@lazyexec` function behaves differently depending on **context**:

| Context | Call returns |
|---------|--------------|
| **Inside another `@lazyexec`** (graph building) | `Node` object (for dependency tracking) |
| **Direct call** (REPL, tests, scripts) | **Executed value** (runs the DAG automatically) |

```python
from laazy import lazyexec, toplevel

@lazyexec
def b() -> int:
    return 2

@lazyexec
def a() -> int:
    return b() * 2   # inside node → gets Node, tracks dependency

# Direct call: executes full DAG, returns value
print(a())        # 4 (not a Node!)
print(b())        # 2

# Graph execution (explicit):
print(toplevel().execute())  # 4
```

This means you can use nodes **transparently** in REPL/tests without `.execute()`.

## Examples

### Linear Pipeline

```python
# examples/pipeline_example.py
from laazy import lazyexec, toplevel, reset_all

@lazyexec
def load_config() -> dict: ...

@lazyexec
def fetch_user() -> dict:
    cfg = load_config()
    ...

@lazyexec
def fetch_posts() -> list:
    user = fetch_user()
    ...

@lazyexec
def render() -> str:
    posts = fetch_posts()
    ...

toplevel().execute()  # runs load_config → fetch_user → fetch_posts → render
```

### Diamond Pattern (Shared Dependency)

```python
# examples/diamond_example.py
from laazy import lazyexec, toplevel, reset_all

@lazyexec
def source() -> int:
    return 10

@lazyexec
def branch_b() -> int:
    return source() * 2

@lazyexec
def branch_c() -> int:
    return source() + 5

@lazyexec
def merge() -> dict:
    return {"b": branch_b(), "c": branch_c(), "sum": branch_b() + branch_c()}

toplevel().execute()
# source() runs ONCE, despite two dependents
# Output: {'b': 20, 'c': 15, 'sum': 35}
```

### Advanced Features

```python
# examples/advanced_example.py
from laazy import lazyexec, toplevel, reset_all, get_node, nodes_with_tag

# nocache: always re-execute
@lazyexec(nocache=True)
def random_value() -> int: ...

# allow_recursion + max_recursion_depth: controlled cycles
@lazyexec(allow_recursion=True, max_recursion_depth=10)
def ping() -> int: ...

# tags: categorize and filter
@lazyexec(tags=("io", "network"))
def fetch_api() -> dict: ...

# Get nodes by tag
io_nodes = nodes_with_tag("io")

# Get node by custom name
node = get_node("my_custom_name")
```

## API Reference

### `lazyexec(func=None, *, allow_recursion=False, nocache=False, max_recursion_depth=1000, name=None, tags=())`

Decorator factory. Returns a `Node` instance that wraps `func`.

Can be used as `@lazyexec` or `@lazyexec()`.

### `node` (backward compat)

Alias for `lazyexec()`. Kept for compatibility.

### `toplevel() -> Node`

Returns the most recently registered node.

### `reset_all() -> None`

Clears cached results for all registered nodes.

### `list_nodes() -> list[Node]`

Returns all registered nodes in definition order.

### `get_node(name: str) -> Node | None`

Get a node by its registered name.

### `nodes_with_tag(tag: str) -> list[Node]`

Get all nodes that have the given tag.

### `clear_registry() -> None`

Clear all registered nodes (useful for testing).

### `Node` Class

```python
@dataclass(slots=True)
class Node:
    func: Callable           # The wrapped function
    name: str                # Function name (or custom name)
    inputs: tuple[str, ...]  # Parameter names (without defaults)
    outputs: tuple[str, ...] # Return type name(s)
    
    # Configuration
    allow_recursion: bool
    nocache: bool
    max_recursion_depth: int
    tags: tuple[str, ...]
    
    def execute(self) -> Any:          # Run this node + dependencies
    def reset(self) -> None:           # Clear cache
    def __call__(self) -> Any:         # Alias for execute()
    def __iter__(self):                # Iterate over result
    def __getitem__(self, key):        # Index into result
    def __len__(self) -> int:          # Length of result
    def __bool__(self) -> bool:        # Truthiness of result
    def __contains__(self, item):      # Membership test
    def __getattr__(self, name):       # Delegate to result
    def __format__(self, spec):        # Format spec (e.g. f"{node:,.2f}")
    # + all arithmetic/comparison operators
```

## Design Principles

1. **Explicit dependencies via calls** – No separate graph definition; the function body *is* the graph
2. **Lazy by default** – Nothing runs until `.execute()` is called (or direct call)
3. **Memoized** – Each node computes at most once per execution (unless `nocache=True`)
4. **Composable** – Nodes are first-class values; can be passed, stored, combined
5. **Cycle-safe** – Detects cycles, allows opt-in with depth limit
6. **Minimal API** – Core functions: `lazyexec`, `toplevel`, `reset_all`, `list_nodes`, `get_node`, `nodes_with_tag`, `clear_registry`

## Limitations & Gotchas

| Issue | Workaround |
|-------|------------|
| No cycle detection (without `allow_recursion`) | Cycles raise `RecursionError` |
| No parallel execution | Sequential only; PRs welcome |
| No async support | Sync only; use `asyncio.to_thread` if needed |
| Global registry | All nodes share one registry; not isolated |
| `toplevel()` picks last | Use `list_nodes()[i]` or `get_node(name)` for specific entry points |
| Functions with parameters | Not supported for dependency tracking; use closure or class for paramized nodes |

## License

MIT