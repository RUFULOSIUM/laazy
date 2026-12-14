def main() -> None:
    print("laazy – Lazy DAG execution")
    print("Import: from laazy import lazyexec, toplevel")
    print("  @lazyexec           # basic usage")
    print("  @lazyexec(nocache=True)")
    print("  @lazyexec(allow_recursion=True, max_recursion_depth=100)")
    print("  @lazyexec(tags=('io', 'network'))")