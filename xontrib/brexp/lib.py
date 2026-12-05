from collections import OrderedDict
from dataclasses import dataclass, field, fields, replace


@dataclass(frozen=True, kw_only=True)
class Options:
    """brexp settings object"""

    l_brace_len: int = field(init=False)
    r_brace_len: int = field(init=False)
    comma_len: int = field(init=False)
    seq_len: int = field(init=False)
    escape_len: int = field(init=False)
    l_brace: str = "{"
    r_brace: str = "}"
    comma: str = ","
    seq: str = ".."
    escape: str = "\\"
    max_exp: int = 0
    engine: str = "built-in"

    def __post_init__(self) -> None:
        object.__setattr__(self, "l_brace_len", len(self.l_brace))
        object.__setattr__(self, "r_brace_len", len(self.r_brace))
        object.__setattr__(self, "comma_len", len(self.comma))
        object.__setattr__(self, "seq_len", len(self.seq))
        object.__setattr__(self, "escape_len", len(self.escape))

    def _asdict(self) -> dict[str, object]:
        return {
            f.name: getattr(self, f.name) for f in fields(self) if f.init
        }

    def _replace(self, **changes: object) -> "Options":
        flds = [f.name for f in fields(self) if f.init]
        return replace(
            self, **{k: v for k, v in changes.items() if k in flds}
        )


class SizedDict(OrderedDict):
    """Ordered dictionary with a fixed maximum number of entries."""

    def __init__(self, /, *args, maxsize=3, **kwargs):
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self.maxsize = maxsize
        super().__init__()
        for k, v in dict(*args, **kwargs).items():
            self[k] = v

    def __setitem__(self, key, value):
        if key in self:
            super().__setitem__(key, value)
            self.move_to_end(key, last=True)
            return
        if len(self) >= self.maxsize:
            super().popitem(last=False)
        super().__setitem__(key, value)

    def __getitem__(self, key):
        value = super().__getitem__(key)
        self.move_to_end(key, last=True)
        return value

    def _disabled(self, *args, **kwargs):
        raise TypeError(
            f"{type(self).__name__} does not support this operation"
        )

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    update = _disabled
    setdefault = _disabled
    # popitem = _disabled
