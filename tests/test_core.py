"""Core tests for laazy."""
from laazy import lazyexec, toplevel, reset_all, list_nodes, get_node, nodes_with_tag, Node, clear_registry


def setup_function():
    """Clear registry before each test."""
    clear_registry()


def teardown_function():
    """Clear registry after each test."""
    clear_registry()


def test_basic_execution():
    """Test basic lazy execution."""
    @lazyexec
    def a() -> int:
        return 1

    @lazyexec
    def b() -> int:
        return a() + 2

    result = toplevel().execute()
    assert result == 3


def test_memoization():
    """Test that nodes are memoized."""
    call_count = 0

    @lazyexec
    def counter() -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    @lazyexec
    def uses_counter() -> int:
        return counter() + counter()

    # First call
    assert uses_counter() == 2
    assert call_count == 1  # counter only called once due to memoization

    # Second call uses cache
    assert uses_counter() == 2
    assert call_count == 1


def test_reset_all():
    """Test reset_all clears cache."""
    call_count = 0

    @lazyexec
    def counter() -> int:
        nonlocal call_count
        call_count += 1
        return call_count

    assert counter() == 1
    assert counter() == 1  # cached

    reset_all()
    assert counter() == 2  # re-executed after reset


def test_diamond_pattern():
    """Test diamond pattern - shared dependency executes once."""
    call_count = 0

    @lazyexec
    def source() -> int:
        nonlocal call_count
        call_count += 1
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

    result = merge()
    assert result == {"b": 20, "c": 15, "sum": 35}
    assert call_count == 1  # source only executed once


def test_nocache():
    """Test nocache forces re-execution."""
    call_count = 0

    @lazyexec(nocache=True)
    def random_value() -> int:
        nonlocal call_count
        call_count += 1
        return call_count * 10

    @lazyexec(nocache=True)
    def uses_random() -> int:
        return random_value() + random_value()

    assert uses_random() == 30  # 10 + 20
    assert uses_random() == 70  # 30 + 40
    assert call_count == 4


def test_allow_recursion():
    """Test allow_recursion with max_recursion_depth."""
    @lazyexec(allow_recursion=True, max_recursion_depth=5)
    def ping() -> int:
        return pong() + 1

    @lazyexec(allow_recursion=True, max_recursion_depth=5)
    def pong() -> int:
        return ping() + 1

    # Should hit max_recursion_depth
    try:
        ping()
        assert False, "Expected RecursionError"
    except RecursionError:
        pass


def test_tags():
    """Test tagging and filtering nodes."""
    @lazyexec(tags=("io", "network"))
    def fetch_api() -> dict:
        return {"data": "api"}

    @lazyexec(tags=("io", "database"))
    def query_db() -> list:
        return [1, 2, 3]

    @lazyexec(tags=("compute",))
    def process() -> str:
        return "done"

    io_nodes = nodes_with_tag("io")
    assert len(io_nodes) == 2
    assert {n.name for n in io_nodes} == {"fetch_api", "query_db"}

    compute_nodes = nodes_with_tag("compute")
    assert len(compute_nodes) == 1
    assert compute_nodes[0].name == "process"


def test_get_node():
    """Test get_node by name."""
    @lazyexec(name="custom_name")
    def original() -> str:
        return "hello"

    node = get_node("custom_name")
    assert node is not None
    assert node.name == "custom_name"
    assert node() == "hello"


def test_list_nodes():
    """Test list_nodes returns nodes in definition order."""
    @lazyexec
    def first() -> int:
        return 1

    @lazyexec
    def second() -> int:
        return 2

    @lazyexec
    def third() -> int:
        return 3

    nodes = list_nodes()
    assert len(nodes) == 3
    assert [n.name for n in nodes] == ["first", "second", "third"]


def test_node_operators():
    """Test Node arithmetic and comparison operators."""
    @lazyexec
    def a() -> int:
        return 10

    @lazyexec
    def b() -> int:
        return 5

    # Arithmetic
    assert a() + b() == 15
    assert a() - b() == 5
    assert a() * b() == 50
    assert a() / b() == 2.0
    assert a() // b() == 2
    assert a() % b() == 0
    assert a() ** b() == 100000

    # Comparison
    assert a() > b()
    assert a() >= b()
    assert b() < a()
    assert b() <= a()
    assert a() != b()
    assert a() == 10


def test_node_container_ops():
    """Test Node container-like operations."""
    @lazyexec
    def numbers() -> list[int]:
        return [1, 2, 3]

    # Iteration
    assert list(numbers()) == [1, 2, 3]

    # Indexing
    assert numbers()[0] == 1

    # Length
    assert len(numbers()) == 3

    # Contains
    assert 2 in numbers()

    # Boolean
    assert bool(numbers())

    # Attribute access works when used inside another node (returns PartialNode)
    @lazyexec
    def user() -> dict:
        return {"name": "Alice", "age": 30}

    @lazyexec
    def greet() -> str:
        u = user()
        return f"Hello {u.name}"  # u is PartialNode, .name works

    assert greet() == "Hello Alice"


def test_parameterized_nodes():
    """Test nodes with parameters."""
    @lazyexec
    def add(x: int, y: int) -> int:
        return x + y

    assert add(2, 3) == 5
    assert add(10, 20) == 30
    # Same args should be cached
    assert add(2, 3) == 5


def test_toplevel_empty():
    """Test toplevel raises when no nodes defined."""
    clear_registry()
    try:
        toplevel()
        assert False, "Expected RuntimeError"
    except RuntimeError as e:
        assert "No nodes defined" in str(e)