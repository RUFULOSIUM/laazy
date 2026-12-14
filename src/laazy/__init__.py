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
]
__version__ = "0.1.0"