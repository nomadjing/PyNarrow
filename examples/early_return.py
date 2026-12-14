def process(x: int | str | None) -> int:
    if x is None:
        return 0
    if isinstance(x, int):
        return x + 1
    return len(x)
