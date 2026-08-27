from collections.abc import Sequence

from envcut.core import minimize


def test_returns_none_when_full_set_is_not_interesting() -> None:
    observed: list[tuple[str, ...]] = []

    def never_interesting(items: Sequence[str]) -> bool:
        observed.append(tuple(items))
        return False

    assert minimize(["B", "A"], never_interesting) is None
    assert observed == [("A", "B")]


def test_returns_empty_when_base_environment_is_interesting() -> None:
    assert minimize(["B", "A"], lambda _items: True) == ()


def test_finds_deterministic_one_minimal_cause() -> None:
    def interesting(items: Sequence[str]) -> bool:
        return {"BAD_MODE", "REGION"} <= set(items)

    result = minimize(
        ["NOISE_B", "REGION", "NOISE_A", "BAD_MODE"],
        interesting,
    )

    assert result == ("BAD_MODE", "REGION")
    assert interesting(result)
    assert all(not interesting(result[:index] + result[index + 1 :]) for index in range(2))


def test_removes_redundancy_left_by_non_monotonic_search_path() -> None:
    def interesting(items: Sequence[str]) -> bool:
        selected = set(items)
        return selected == {"A", "B", "C"} or selected == {"A"}

    assert minimize(["C", "B", "A"], interesting) == ("A",)


def test_never_passes_duplicate_or_unsorted_keys_to_oracle() -> None:
    observed: list[tuple[str, ...]] = []

    def interesting(items: Sequence[str]) -> bool:
        observed.append(tuple(items))
        return "B" in items

    assert minimize(["B", "A", "B"], interesting) == ("B",)
    assert all(items == tuple(sorted(set(items))) for items in observed)
