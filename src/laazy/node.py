from __future__ import annotations
import contextvars
import inspect
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, get_type_hints
from functools import wraps


# Context variables for execution state
_in_node_execution: contextvars.ContextVar[bool] = contextvars.ContextVar("_in_node_execution", default=False)
_recursion_depth: contextvars.ContextVar[int] = contextvars.ContextVar("_recursion_depth", default=0)
_current_call_stack: contextvars.ContextVar[list[str]] = contextvars.ContextVar("_current_call_stack", default=[])

def _get_call_stack() -> list[str]:
    """Get current call stack, initializing if needed."""
    try:
        return _current_call_stack.get()
    except LookupError:
        return []


def _make_cache_key(args: tuple, kwargs: dict) -> tuple:
    """Create a hashable cache key from args and kwargs."""
    return (args, tuple(sorted(kwargs.items())))


class _PartialNode:
    """A node with captured arguments, used during graph building.
    
    Behaves like the computed value - executes when used in operations,
    iterations, comparisons, or when called directly.
    """
    __slots__ = ('_node', '_args', '_kwargs')
    
    def __init__(self, node: Node, args: tuple, kwargs: dict):
        self._node = node
        self._args = args
        self._kwargs = kwargs
    
    def _execute(self):
        return self._node.execute(*self._args, **self._kwargs)
    
    def __call__(self, *args, **kwargs):
        # Allow chaining calls (rare but possible)
        return self._node.execute(*args, **kwargs)
    
    def execute(self):
        """Execute the node with captured arguments."""
        return self._execute()
    
    # Arithmetic operators - auto-execute
    def __add__(self, other):
        return self._execute() + (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __radd__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) + self._execute()
    def __sub__(self, other):
        return self._execute() - (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rsub__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) - self._execute()
    def __mul__(self, other):
        return self._execute() * (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rmul__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) * self._execute()
    def __truediv__(self, other):
        return self._execute() / (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rtruediv__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) / self._execute()
    def __floordiv__(self, other):
        return self._execute() // (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rfloordiv__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) // self._execute()
    def __mod__(self, other):
        return self._execute() % (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rmod__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) % self._execute()
    def __pow__(self, other):
        return self._execute() ** (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __rpow__(self, other):
        return (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other) ** self._execute()
    
    # Comparison operators
    def __eq__(self, other):
        return self._execute() == (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __lt__(self, other):
        return self._execute() < (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __le__(self, other):
        return self._execute() <= (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __gt__(self, other):
        return self._execute() > (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    def __ge__(self, other):
        return self._execute() >= (other._execute() if isinstance(other, _PartialNode) else other.execute() if isinstance(other, Node) else other)
    
    # Container-like operations
    def __iter__(self):
        return iter(self._execute())
    def __getitem__(self, key):
        return self._execute()[key]
    def __len__(self):
        return len(self._execute())
    def __bool__(self):
        return bool(self._execute())
    def __contains__(self, item):
        return item in self._execute()
    
    # Attribute access
    def __getattr__(self, name):
        result = self._execute()
        try:
            return getattr(result, name)
        except AttributeError:
            # Also try dict key access for convenience
            if isinstance(result, dict) and name in result:
                return result[name]
            raise AttributeError(f"'{self._node.name}' node result has no attribute '{name}'")
    
    def __repr__(self):
        return f"<PartialNode {self._node.name}{self._args} {self._kwargs}>"

    def __format__(self, spec: str):
        return format(self._execute(), spec)


@dataclass(slots=True)
class Node:
    """A node in the computation graph. Behaves like its computed value."""
    func: Callable
    name: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...] = ()
    
    # Configuration
    allow_recursion: bool = False
    nocache: bool = False
    max_recursion_depth: int = 1000
    tags: tuple[str, ...] = ()
    
    # Runtime state - cache keyed by arguments
    _cache: dict = field(default_factory=dict, init=False, repr=False)

    def execute(self, *args, **kwargs) -> Any:
        """Execute this node with given arguments (parents first)."""
        cache_key = _make_cache_key(args, kwargs)
        
        # Check cache unless nocache
        if not self.nocache and cache_key in self._cache:
            return self._cache[cache_key]

        # Recursion depth check
        depth = _recursion_depth.get()
        if depth >= self.max_recursion_depth:
            raise RecursionError(f"Max recursion depth ({self.max_recursion_depth}) exceeded in node '{self.name}'")
        
        # Recursion detection (cycle detection) - use name + args for cycle detection
        call_stack = _get_call_stack()
        stack_key = (self.name, cache_key)
        if stack_key in call_stack and not self.allow_recursion:
            cycle_start = call_stack.index(stack_key)
            cycle = " → ".join(f"{n}({a})" for n, a in call_stack[cycle_start:] + [(self.name, cache_key)])
            raise RecursionError(f"Cycle detected: {cycle}")

        # Set context: we're inside a node execution (graph building mode)
        token_exec = _in_node_execution.set(True)
        token_depth = _recursion_depth.set(depth + 1)
        token_stack = _current_call_stack.set(call_stack + [stack_key])
        
        try:
            # Execute the function with arguments.
            # The function body should call parent nodes directly (e.g., load_config()).
            # Those calls return Node objects whose .execute() runs recursively.
            result = self.func(*args, **kwargs)
            self._cache[cache_key] = result
            return result
        finally:
            _in_node_execution.reset(token_exec)
            _recursion_depth.reset(token_depth)
            _current_call_stack.reset(token_stack)

    # ----- Implicit execution: behave like the computed value -----
    
    def __call__(self, *args, **kwargs) -> Any:
        return self.execute(*args, **kwargs)

    def __iter__(self):
        return iter(self.execute())

    def __getitem__(self, key):
        return self.execute()[key]

    def __len__(self):
        return len(self.execute())

    def __bool__(self):
        return bool(self.execute())

    def __contains__(self, item):
        return item in self.execute()

    # Arithmetic operators (execute with no args for backward compat)
    def __add__(self, other):
        return self.execute() + (other.execute() if isinstance(other, Node) else other)
    def __radd__(self, other):
        return (other.execute() if isinstance(other, Node) else other) + self.execute()
    def __sub__(self, other):
        return self.execute() - (other.execute() if isinstance(other, Node) else other)
    def __rsub__(self, other):
        return (other.execute() if isinstance(other, Node) else other) - self.execute()
    def __mul__(self, other):
        return self.execute() * (other.execute() if isinstance(other, Node) else other)
    def __rmul__(self, other):
        return (other.execute() if isinstance(other, Node) else other) * self.execute()
    def __truediv__(self, other):
        return self.execute() / (other.execute() if isinstance(other, Node) else other)
    def __rtruediv__(self, other):
        return (other.execute() if isinstance(other, Node) else other) / self.execute()
    def __floordiv__(self, other):
        return self.execute() // (other.execute() if isinstance(other, Node) else other)
    def __rfloordiv__(self, other):
        return (other.execute() if isinstance(other, Node) else other) // self.execute()
    def __mod__(self, other):
        return self.execute() % (other.execute() if isinstance(other, Node) else other)
    def __rmod__(self, other):
        return (other.execute() if isinstance(other, Node) else other) % self.execute()
    def __pow__(self, other):
        return self.execute() ** (other.execute() if isinstance(other, Node) else other)
    def __rpow__(self, other):
        return (other.execute() if isinstance(other, Node) else other) ** self.execute()

    # Comparison operators
    def __eq__(self, other):
        return self.execute() == (other.execute() if isinstance(other, Node) else other)
    def __lt__(self, other):
        return self.execute() < (other.execute() if isinstance(other, Node) else other)
    def __le__(self, other):
        return self.execute() <= (other.execute() if isinstance(other, Node) else other)
    def __gt__(self, other):
        return self.execute() > (other.execute() if isinstance(other, Node) else other)
    def __ge__(self, other):
        return self.execute() >= (other.execute() if isinstance(other, Node) else other)

    # Boolean
    def __bool__(self):
        return bool(self.execute())

    def __getattr__(self, name):
        # Delegate attribute access to the computed result (no args)
        result = self.execute()
        try:
            return getattr(result, name)
        except AttributeError:
            # Also try dict key access for convenience
            if isinstance(result, dict) and name in result:
                return result[name]
            raise AttributeError(f"'{self.name}' node result has no attribute '{name}'")

    def __repr__(self):
        if self._cache:
            items = ", ".join(f"{k}: {v!r}" for k, v in self._cache.items())
            return f"<Node {self.name} cache={{{items}}}>"
        return f"<Node {self.name} (pending)>"

    def __format__(self, spec: str):
        return format(self.execute(), spec)

    def reset(self) -> None:
        """Clear all cached results for re-execution."""
        self._cache.clear()


class _NodeBuilder:
    """Context for building the node graph during decoration."""
    _registry: dict[str, Node] = {}
    _lock = threading.Lock()

    @classmethod
    def register(cls, node: Node) -> None:
        with cls._lock:
            cls._registry[node.name] = node

    @classmethod
    def get(cls, name: str) -> Node | None:
        return cls._registry.get(name)

    @classmethod
    def clear(cls) -> None:
        with cls._lock:
            cls._registry.clear()


def lazyexec(
    func: Callable | None = None,
    *,
    allow_recursion: bool = False,
    nocache: bool = False,
    max_recursion_depth: int = 1000,
    name: str | None = None,
    tags: tuple[str, ...] = (),
):
    """
    Decorator that turns a function into a lazy-executed Node.
    
    The function can call other @lazyexec-decorated functions to declare dependencies.
    Dependencies are executed first (topological order).
    
    Functions CAN now accept parameters. Each unique argument combination is cached separately.
    
    Args:
        allow_recursion: Allow recursive/cyclic calls (default: False)
        nocache: Disable memoization for this node (default: False)
        max_recursion_depth: Maximum call stack depth (default: 1000)
        name: Custom name for the node (default: function name)
        tags: Tags for categorization/filtering (default: empty)
    
    Example:
        @lazyexec
        def a() -> int:
            return 1
        
        @lazyexec(nocache=True)
        def b() -> int:
            return a() + 2
        
        @lazyexec(allow_recursion=True, max_recursion_depth=1000)
        def fib(n: int) -> int:
            if n <= 1:
                return n
            return fib(n-1) + fib(n-2)
        
        print(b())       # 3
        print(fib(35))   # 9227465 (fast with memoization!)
    
    Can be used as @lazyexec or @lazyexec().
    """
    def decorator(func: Callable) -> Node:
        sig = inspect.signature(func)
        type_hints = get_type_hints(func)
        
        # Inputs = parameters without defaults (required args)
        inputs = tuple(
            p.name for p in sig.parameters.values()
            if p.default is inspect.Parameter.empty
        )
        
        # Output = return type annotation (if present)
        return_annotation = type_hints.get('return', None)
        outputs = (return_annotation.__name__ if hasattr(return_annotation, '__name__') else str(return_annotation),) if return_annotation else ()
        
        node_name = name or func.__name__
        
        node_obj = Node(
            func=func,
            name=node_name,
            inputs=inputs,
            outputs=outputs,
            allow_recursion=allow_recursion,
            nocache=nocache,
            max_recursion_depth=max_recursion_depth,
            tags=tags,
        )
        
        _NodeBuilder.register(node_obj)

        @wraps(func)
        def wrapper(*args, **kwargs):
            # Context-aware: if we're inside a node execution (graph building),
            # return a PartialNode that captures args for dependency tracking.
            # Otherwise, execute and return the actual value.
            if _in_node_execution.get():
                return _PartialNode(node_obj, args, kwargs)
            # Direct call outside graph building: execute and return value
            return node_obj.execute(*args, **kwargs)

        # Attach metadata for introspection
        wrapper._node = node_obj
        wrapper._is_node = True
        
        return wrapper
    
    # Support both @lazyexec and @lazyexec()
    if func is not None:
        return decorator(func)
    return decorator


# Backward compatibility alias
node = lazyexec()


def toplevel() -> Node:
    """
    Get the last-created node as the entry point for execution.
    Call .execute() on it to run the entire dependency chain.
    """
    if not _NodeBuilder._registry:
        raise RuntimeError("No nodes defined. Decorate functions with @lazyexec first.")
    
    # Return the most recently registered node
    last_node = list(_NodeBuilder._registry.values())[-1]
    return last_node


def reset_all() -> None:
    """Reset all nodes for fresh execution."""
    for n in _NodeBuilder._registry.values():
        n.reset()


def list_nodes() -> list[Node]:
    """List all registered nodes in definition order."""
    return list(_NodeBuilder._registry.values())


def get_node(name: str) -> Node | None:
    """Get a node by name."""
    return _NodeBuilder.get(name)


def nodes_with_tag(tag: str) -> list[Node]:
    """Get all nodes that have the given tag."""
    return [n for n in _NodeBuilder._registry.values() if tag in n.tags]


# Convenience exports
__all__ = [
    "lazyexec",
    "node",  # backward compat
    "toplevel",
    "reset_all",
    "list_nodes",
    "get_node",
    "nodes_with_tag",
    "Node",
]