"""laazy – Lazy DAG execution for Python."""

from .node import (
    lazyexec,
    node,  # backward compat
    toplevel,
    reset_all,
    list_nodes,
    get_node,
    nodes_with_tag,
    Node,
    _NodeBuilder,
)

__all__ = [
    "lazyexec",
    "node",
    "toplevel",
    "reset_all",
    "list_nodes",
    "get_node",
    "nodes_with_tag",
    "Node",
    "clear_registry",
]
__version__ = "0.1.0"


def clear_registry() -> None:
    """Clear all registered nodes (useful for testing)."""
    _NodeBuilder.clear()