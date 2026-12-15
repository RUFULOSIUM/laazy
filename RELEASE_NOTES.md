# laazy v0.1.0 — Initial Release

## 🎉 What is laazy?

**laazy** is a tiny, dependency-free Python library for **lazy DAG (Directed Acyclic Graph) execution**.
Decorate functions with `@lazyexec`, call other decorated functions inside them to declare dependencies,
then run the whole graph with `toplevel().execute()`.

Nothing runs until you ask for it. Parents execute before children automatically. Shared dependencies
run only once. Results are memoized per `execute()` call.

## ✨ Features

| Feature | Description |
|---------|-------------|
| `@lazyexec` decorator | Turn any function into a lazy node. Use as `@lazyexec` or `@lazyexec()`. |
| DAG execution | Dependencies execute first (topological sort). Parents before children. |
| Memoization | Each node computes at most once per `execute()` call (unless `nocache=True`). |
| Diamond patterns | Shared dependencies run exactly once, even with multiple dependents. |
| Parameters | Nodes can take arguments. Each unique argument combo is cached separately. |
| `nocache` | Disable memoization for volatile data (e.g. live FX rates, timestamps). |
| `allow_recursion` | Opt-in to recursive/cyclic calls with `max_recursion_depth` guard. |
| Tags | Categorize nodes with `tags=("io", "network")` and filter with `nodes_with_tag()`. |
| Operators | `+ - * / // % **`, `== != < <= > >=`, `in`, `len()`, `bool()`, iteration, indexing, attribute access. |
| `__format__` | f-string specs work transparently: `f"{node:,.2f}"`. |
| Transparent value | A `Node` behaves like its computed result inside other nodes and in f-strings. |
| Dual calling | Inside a node → returns a `Node` (dependency tracking). Direct call → executes and returns value. |
| `reset_all()` | Clear all caches for a fresh run. |
| `list_nodes()` / `get_node()` | Introspect the registry. |
| `clear_registry()` | Wipe the registry (useful for testing). |

## 📦 Installation

```bash
pip install git+https://github.com/RUFULOSIUM/laazy.git
```

Or clone and install editable:

```bash
git clone https://github.com/RUFULOSIUM/laazy.git
cd laazy
pip install -e .
```

## 🚀 Quick Example

```python
from laazy import lazyexec, toplevel

@lazyexec
def load_config() -> dict:
    return {"api_key": "secret-123"}

@lazyexec
def fetch_user() -> dict:
    cfg = load_config()          # ← dependency declared by calling
    return {"id": 42, "token": cfg["api_key"]}

@lazyexec
def render_report() -> str:
    user = fetch_user()
    return f"User {user['id']} authenticated"

result = toplevel().execute()
print(result)  # "User 42 authenticated"
```

## 📊 Real-World Example: E-commerce Analytics

See `examples/nested_example.py` for a full pipeline:

- Raw data sources → cleaning → enrichment → aggregation → FX conversion → final report
- Diamond patterns (shared dependencies executed once)
- `nocache` for live exchange rates
- f-string formatting on Node values (`f"${sales:,.2f}"`)
- Dict attribute access on Node results (`order.customer_name`)
- Tags for grouping (io, compute, report)
- Recursive node with `allow_recursion`

Run it:

```bash
python -m examples.nested_example
```

## 📚 Full Documentation

See [README.md](https://github.com/RUFULOSIUM/laazy/blob/main/README.md) for the complete API reference, design principles, limitations, and more examples.

## 🧪 Testing

```bash
pip install -e ".[dev]"
pytest
```

CI runs on Python 3.11, 3.12, and 3.13 via GitHub Actions.

## 📄 License

MIT

---

**Repo:** https://github.com/RUFULOSIUM/laazy
