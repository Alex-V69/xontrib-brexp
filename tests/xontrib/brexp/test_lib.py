import pytest

from xontrib.brexp.lib import SizedDict


def test_evicts_oldest_on_overflow():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2
    d["c"] = 3

    assert list(d.items()) == [("b", 2), ("c", 3)]


def test_updating_existing_key_does_not_evict():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2
    d["a"] = 99

    assert list(d.items()) == [("b", 2), ("a", 99)]


def test_getitem_updates_recency():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2
    assert d["a"] == 1  # "a" becomes most recent; "b" is now oldest

    d["c"] = 3
    assert list(d.items()) == [("a", 1), ("c", 3)]


def test_get_updates_recency_and_handles_missing():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2

    assert d.get("missing") is None
    assert list(d.keys()) == ["a", "b"]

    assert d.get("a") == 1
    d["c"] = 3
    assert list(d.items()) == [("a", 1), ("c", 3)]


def test_init_trims_excess_items():
    d = SizedDict([("a", 1), ("b", 2), ("c", 3), ("d", 4)], maxsize=2)
    assert list(d.items()) == [("c", 3), ("d", 4)]


@pytest.mark.parametrize("bad_size", [0, -1])
def test_invalid_maxsize_raises(bad_size):
    with pytest.raises(ValueError):
        SizedDict(maxsize=bad_size)


def test_get_missing_key_returns_default_and_preserves_order():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2

    assert d.get("missing") is None
    assert d.get("missing", "fallback") == "fallback"
    assert list(d.keys()) == ["a", "b"]


def test_get_existing_key_with_none_value_updates_recency():
    d = SizedDict(maxsize=2)
    d["a"] = None
    d["b"] = 2

    assert d.get("a", "not-found") is None  # None because it's a's value.
    d["c"] = 3

    assert list(d.items()) == [("a", None), ("c", 3)]


def test_get_existing_key_promotes_to_most_recent():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2

    assert d.get("a") == 1
    assert list(d.keys()) == ["b", "a"]

    d["c"] = 3
    assert list(d.keys()) == ["a", "c"]


def test_getitem_missing_key_raises_keyerror_and_preserves_order():
    d = SizedDict(maxsize=2)
    d["a"] = 1
    d["b"] = 2

    with pytest.raises(KeyError):
        _ = d["missing"]

    assert list(d.items()) == [("a", 1), ("b", 2)]
