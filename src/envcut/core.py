"""Pure deterministic reduction."""

from collections.abc import Callable, Sequence

Oracle = Callable[[Sequence[str]], bool]


def _partitions(items: tuple[str, ...], count: int) -> tuple[tuple[str, ...], ...]:
    size, extra = divmod(len(items), count)
    parts: list[tuple[str, ...]] = []
    start = 0
    for index in range(count):
        stop = start + size + (1 if index < extra else 0)
        parts.append(items[start:stop])
        start = stop
    return tuple(parts)


def _without(
    items: tuple[str, ...],
    removed: tuple[str, ...],
) -> tuple[str, ...]:
    removed_keys = set(removed)
    return tuple(item for item in items if item not in removed_keys)


def _ensure_one_minimal(
    items: tuple[str, ...],
    is_interesting: Oracle,
) -> tuple[str, ...]:
    current = items
    while current:
        for index in range(len(current)):
            candidate = current[:index] + current[index + 1 :]
            if is_interesting(candidate):
                current = candidate
                break
        else:
            return current
    return current


def minimize(
    keys: Sequence[str],
    is_interesting: Oracle,
) -> tuple[str, ...] | None:
    """Return a deterministic 1-minimal interesting subset, or None."""
    current = tuple(sorted(set(keys)))
    if not is_interesting(current):
        return None
    if not current or is_interesting(()):
        return ()

    granularity = 2
    while len(current) >= 2:
        parts = _partitions(current, granularity)
        reduced = False

        for part in parts:
            complement = _without(current, part)
            if is_interesting(complement):
                current = complement
                granularity = max(granularity - 1, 2)
                reduced = True
                break
        if reduced:
            continue

        for part in parts:
            if is_interesting(part):
                current = part
                granularity = 2
                reduced = True
                break
        if reduced:
            continue

        if granularity == len(current):
            break
        granularity = min(len(current), granularity * 2)

    return _ensure_one_minimal(current, is_interesting)
