import pytest
from xonsh.built_ins import XSH
from xonsh.events import events
from xonsh.history.json import JsonHistory
from xonsh.history.sqlite import SqliteHistory

import xontrib.brexp as brexp


@pytest.fixture(autouse=True)
def reset_history_state():
    if XSH.env:
        brexp.load_env(
            l_brace="{",
            r_brace="}",
            comma=",",
            seq="..",
            escape="\\",
            engine="built-in",
            max_exp=0,
        )

    yield

    brexp._on_postcommand()


def _make_history(backend, tmp_path):
    if backend == "json":
        return JsonHistory(
            filename=str(tmp_path / "history.json"), gc=False
        )
    return SqliteHistory(
        filename=str(tmp_path / "history.sqlite"), gc=False
    )


def _history_inputs(history, backend):
    if backend == "json":
        return [entry["inp"] for entry in history.buffer]
    return history.inps


def _append_transformed(history, original, rtn=0, final_command=None):
    expanded = brexp.main(original)
    if final_command is not None:
        assert brexp.main(expanded) is None
        assert brexp.main(final_command) is None
        expanded = final_command

    events.on_precommand.fire(cmd=expanded)
    history.append({"inp": expanded, "rtn": rtn, "ts": [0, 1]})
    return expanded


@pytest.mark.parametrize("backend", ["json", "sqlite"])
@pytest.mark.parametrize(
    "command",
    ["echo {a,b}", "echo {1..3}", "echo {a,{b,c}}"],
)
def test_original_command_is_saved(
    backend, command, monkeypatch, tmp_path
):
    history = _make_history(backend, tmp_path)
    monkeypatch.setattr(XSH, "history", history)

    _append_transformed(history, command)

    assert _history_inputs(history, backend) == [command]


@pytest.mark.parametrize("backend", ["json", "sqlite"])
def test_unexpanded_command_is_saved_unchanged(
    backend, monkeypatch, tmp_path
):
    history = _make_history(backend, tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo plain"

    assert brexp.main(command) is None
    events.on_precommand.fire(cmd=command)
    history.append({"inp": command, "rtn": 0, "ts": [0, 1]})

    assert _history_inputs(history, backend) == [command]


@pytest.mark.parametrize("backend", ["json", "sqlite"])
def test_cached_repeated_command_is_saved_each_time(
    backend, monkeypatch, tmp_path
):
    history = _make_history(backend, tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo {a,b}"

    _append_transformed(history, command)
    brexp._on_postcommand()
    _append_transformed(history, command)

    assert _history_inputs(history, backend) == [command, command]


@pytest.mark.parametrize("backend", ["json", "sqlite"])
def test_failed_command_preserves_original_and_return_code(
    backend, monkeypatch, tmp_path
):
    history = _make_history(backend, tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo {a,b}"

    _append_transformed(history, command, rtn=1)

    assert _history_inputs(history, backend) == [command]
    if backend == "json":
        assert history.buffer[-1]["rtn"] == 1
    else:
        assert history.rtns[-1] == 1


@pytest.mark.parametrize("backend", ["json", "sqlite"])
def test_disabled_history_remains_disabled(backend, monkeypatch, tmp_path):
    history = _make_history(backend, tmp_path)
    history.remember_history = False
    monkeypatch.setattr(XSH, "history", history)

    _append_transformed(history, "echo {a,b}")

    assert history.remember_history is False
    assert _history_inputs(history, backend) == []


def test_multiline_and_trailing_whitespace_are_preserved_exactly(
    monkeypatch, tmp_path
):
    history = _make_history("json", tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo {a,b}  \necho done \n"

    _append_transformed(history, command)

    assert history.buffer[-1]["inp"] == command


def test_transform_chain_resolves_back_to_original(monkeypatch, tmp_path):
    history = _make_history("json", tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo {a,b}"
    expanded = brexp.main(command)
    final_command = expanded + " | cat"

    assert brexp.main(expanded) is None
    assert brexp.main(final_command) is None
    events.on_precommand.fire(cmd=final_command)
    history.append({"inp": final_command, "rtn": 0, "ts": [0, 1]})

    assert history.buffer[-1]["inp"] == command


def test_history_append_interception_is_idempotent(monkeypatch, tmp_path):
    history = _make_history("json", tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    command = "echo {a,b}"
    expanded = brexp.main(command)

    events.on_precommand.fire(cmd=expanded)
    wrapper = history.append
    events.on_precommand.fire(cmd=expanded)

    assert history.append is wrapper
    history.append({"inp": expanded, "rtn": 0, "ts": [0, 1]})
    assert history.buffer[-1]["inp"] == command


def test_unload_restores_original_history_append(monkeypatch, tmp_path):
    history = _make_history("json", tmp_path)
    monkeypatch.setattr(XSH, "history", history)
    original_append = history.append
    _append_transformed(history, "echo {a,b}")
    brexp._on_postcommand()

    expanded = brexp.main("echo {c,d}")
    events.on_precommand.fire(cmd=expanded)
    assert history.append is not original_append

    try:
        brexp._unload_xontrib_(XSH)
        assert history.append == original_append
    finally:
        events.on_transform_command.add(brexp.main)
        events.on_precommand.add(brexp._capture_history_input)
        events.on_pre_prompt_format.add(brexp._on_postcommand)
        events.on_pre_cmdloop.add(brexp._on_post_init)
