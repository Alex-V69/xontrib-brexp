r"""
Implement brace expansion for xonsh.

Features:
* Numeric and character ranges (e.g., {00..15}, {A..D})
* Nested braces
* String literal, raw string, and f-string protection
* Backslash escape protection during parsing with
  proper unescaping in output
"""

import string
import subprocess
import sys

from xonsh.built_ins import XSH
from xonsh.events import events

from xontrib.brexp.lib import Options, SizedDict

__all__ = ()
__version__ = "0.1.0"

DEBUG = ""
NORM = string.digits + string.ascii_letters
SPECIAL = "_{}.,\\"
O = Options()  # ruff: ignore[E741]
bracex = None
expand_brace_string = None
engine_expand = None
datetime = None
_HISTORY_APPEND_PATCH = None
_TRANSFORM_STATE = None


def load_env(**kwargs):
    global datetime, bracex, expand_brace_string
    global DEBUG, engine_expand

    def bracex_expand(text, options=O):
        expanded = bracex.expand(
            text, keep_escapes=False, limit=options.max_exp
        )
        return expanded

    def bash_expand(text, options=O):
        sub_res = subprocess.run(
            ["bash", "-c", f"echo {text}"], capture_output=True, text=True
        )
        expanded = [sub_res.stdout.rstrip("\n")]
        return expanded

    def brexp_expand(text, options=O):
        expanded = expand_brace_string(text, options)
        return expanded

    br = XSH.env.get("XONTRIB_BREXP", O._asdict())
    if kwargs:
        opt = XSH.env.get("XONTRIB_BREXP_STATE_OPT")
        if isinstance(opt, Options):
            br = opt._asdict()
            br.update(**kwargs)
        else:
            opt = O._replace(**kwargs)
    else:
        opt = None
    if isinstance(br, str):
        br = O._asdict()

    DEBUG = br.get("debug_path")
    if DEBUG is not None:
        import datetime
    l_brace = br.get("l_brace", "{").strip()
    r_brace = br.get("r_brace", "}").strip()
    comma = (br.get("comma") or br.get("coma") or ",").strip()
    seq = br.get("seq", "..").strip()
    seq_len = len(seq)
    escape = br.get("escape", "\\").strip()
    brace = {l_brace, r_brace, comma, escape}
    forbidden = set("#\"'")
    if any(set(str(v)) & forbidden for v in br.values()):
        err = (
            f"one of the keys contains forbidden characters:\n{forbidden}"
        )
    if any(len(e) != 1 for e in brace):
        err = (
            "len of all ctrl symbols except 'seq' must be 1-character-long"
        )
    elif len(brace | {seq[0]}) < 5:
        err = "all control symbols must be unique"
    elif seq_len == 0:
        err = "'seq' must not be an empty string"
    elif seq_len > 2:
        err = "'seq' must be 2-characters-long at most"
    elif seq[-1] in brace:
        err = "the second 'seq' character must be unique too"
    else:
        err = None
    if err is not None:
        print(err)
    max_exp = br.get("max_exp", 0)
    try:
        max_exp = int(max_exp)
    except ValueError:
        max_exp = 0
        print(
            "brexp Warning: max_exp value was discarded because "
            "it's not a number. Using 0 instead (no limit)",
            file=sys.stderr,
        )

    engine = br.get("engine", O.engine)
    if engine == "bash":
        try:
            res = subprocess.run(
                ["bash", "-c", "echo {1..3}_{a..c}"],
                capture_output=True,
                text=True,
            )
            assert (
                res.stdout.strip() == "1_a 1_b 1_c 2_a 2_b 2_c 3_a 3_b 3_c"
            )
        except (FileNotFoundError, AssertionError):
            print(
                "brexp Warning: "
                "bash engine was requested but not found, using "
                "built-in engine instead...",
                file=sys.stderr,
            )
            engine = O.engine
    elif engine == "bracex":
        try:
            import bracex
        except ModuleNotFoundError:
            print(
                "brexp Warning: "
                "bracex engine was requested but not found, using "
                "built-in engine instead...",
                file=sys.stderr,
            )
            engine = O.engine
    elif engine != O.engine:
        print(
            f"brexp Warning: unknown engine: '{engine}', "
            "using built-in engine instead...",
            file=sys.stderr,
        )
        engine = O.engine

    if engine == "bracex":
        engine_expand = bracex_expand
    elif engine == "bash":
        engine_expand = bash_expand
    else:
        from xontrib.brexp.engine import expand_brace_string

        engine_expand = brexp_expand

    if err:
        if opt:
            opt = opt._replace(max_exp=max_exp, engine=engine)
        else:
            opt = O._replace(max_exp=max_exp, engine=engine)

        print(
            "brexp Warning: "
            "an error occured during parsing of your config."
            f"\nnamely: {err}, brexp will use:\n"
            f"{opt.l_brace} as a left brace\n"
            f"{opt.r_brace} as a right brace\n"
            f"{opt.comma} as a comma\n"
            f"{opt.seq} as a sequence symbol'\n"
            f"and {opt.escape} as escape instead",
            file=sys.stderr,
        )

        XSH.env.update(XONTRIB_BREXP_STATE_OPT=opt)

    else:
        if opt:
            opt = opt._replace(
                l_brace=l_brace,
                r_brace=r_brace,
                comma=comma,
                seq=seq,
                escape=escape,
                max_exp=max_exp,
                engine=engine,
            )
        else:
            opt = O._replace(
                l_brace=l_brace,
                r_brace=r_brace,
                comma=comma,
                seq=seq,
                escape=escape,
                max_exp=max_exp,
                engine=engine,
            )

        XSH.env.update(XONTRIB_BREXP_STATE_OPT=opt)


def match_quoted_string(text, idx):
    n = len(text)
    prefix_chars = set(r"urbfURBF")
    p_end = idx
    while p_end < n and text[p_end] in prefix_chars:
        p_end += 1

    if p_end < n and text[p_end] in ("'", '"'):
        q_char = text[p_end]
        q_len = 1
        if (
            p_end + 2 < n
            and text[p_end + 1] == q_char
            and text[p_end + 2] == q_char
        ):
            q_len = 3

        i = p_end + q_len
        if q_len == 3:
            closing = q_char * 3
            while i < n:
                if text[i] == "\\":
                    i += 2
                elif text[i : i + 3] == closing:
                    i += 3
                    return text[idx:i], i
                else:
                    i += 1
        else:
            closing = q_char
            while i < n:
                if text[i] == "\n":
                    break
                if text[i] == "\\":
                    i += 2
                elif text[i] == closing:
                    i += 1
                    return text[idx:i], i
                else:
                    i += 1
    return None


def tokenize_command(text, options=O):
    """
    Splits command into words, respecting quotes, comments,
    and backslash escapes.
    """
    words = []
    current_word_segments = []
    i = 0
    n = len(text)

    while i < n:
        if text[i].isspace():
            if current_word_segments:
                words.append(current_word_segments)
                current_word_segments = []
            while i < n and text[i].isspace() and text[i] != "\n":
                i += 1
            if i < n and text[i] == "\n":
                words.append([("\n", "normal")])
                i += 1
            continue

        if text[i] == "#":
            if current_word_segments:
                words.append(current_word_segments)
                current_word_segments = []
            start = i
            while i < n and text[i] != "\n":
                i += 1
            words.append([(text[start:i], "comment")])
            continue

        match_lit = match_quoted_string(text, i)
        if match_lit:
            lit_str, end_idx = match_lit
            current_word_segments.append((lit_str, "quoted"))
            i = end_idx
            continue

        start = i
        while i < n:
            if text[i] == options.escape and i + 1 < n:
                i += 2
                continue
            if text[i].isspace() or text[i] == "#":
                break
            if match_quoted_string(text, i):
                break
            i += 1
        if i > start:
            current_word_segments.append((text[start:i], "normal"))

    if current_word_segments:
        words.append(current_word_segments)

    return words


def encode(s: str, o=O):
    if len(s) == 1:
        if o.engine == "bracex":
            if s in SPECIAL:
                return f"_{ord(s)}_"
            return s
        else:
            if s in NORM:
                return s
            return f"_{ord(s)}_"
    else:
        return "".join([encode(c, o=o) for c in s])


def decode(lst: list):
    result = list()
    for text in lst:
        m = len(text)
        i = 0
        start = None
        word = ""
        while i < m:
            if start is None:
                if text[i] == "_":
                    start = i
                else:
                    word += text[i]
            else:
                if text[i] == "_":
                    end = i
                    word += chr(int(text[start + 1 : end]))
                    start = None
            i += 1
        result.append(word)
    return result


def translate(text, o=O):
    i = 0
    m = len(text)
    mtext = list()
    l_brace_ixl = list()
    r_brace_ixl = list()
    comma_ixl = list()
    seq_ixl = list()
    seq_len = len(o.seq)
    combined_ixl = list()
    escape_ixl = list()
    while i < m:
        if text[i] == o.escape and i + 1 < m:
            escape_ixl.append(i)
            mtext.append("")
            mtext.append(encode(text[i + 1]))
            i += 2
            continue
        elif text[i] == o.l_brace:
            l_brace_ixl.append(i)
        elif text[i] == o.r_brace and len(l_brace_ixl) > len(r_brace_ixl):
            r_brace_ixl.append(i)
        elif text[i] == o.comma and len(l_brace_ixl) > len(r_brace_ixl):
            comma_ixl.append(i)
            combined_ixl.append(i)
        elif (
            seq_len == 1
            and i + 2 < m
            and text[i] == o.seq
            and (o.seq != "." or text[i + 2] != ".")
        ):
            seq_ixl.append(i)
            combined_ixl.append(i)
        elif (
            seq_len == 2
            and i + 3 < m
            and text[i : i + 2] == o.seq
            and (o.seq != ".." or text[i + 3] != ".")
        ):
            seq_ixl.append(i)
            combined_ixl.append(i)
            mtext.append(encode(text[i : i + 2]))
            mtext.append("")
            i += 2
            continue
        mtext.append(encode(text[i]))
        i += 1

    if (
        r_brace_ixl
        and len(l_brace_ixl) >= len(r_brace_ixl)
        and (
            (rb_max_ix := r_brace_ixl[-1])
            > (l_brace_min_ix := l_brace_ixl[0])
        )
        and combined_ixl
        and any(l_brace_min_ix < i < rb_max_ix for i in combined_ixl)
    ):
        modified = False
        for comma_ix in comma_ixl:
            if l_brace_min_ix < comma_ix < rb_max_ix:
                mtext[comma_ix] = ","
                modified = True
        for seq_ix in seq_ixl:
            if l_brace_min_ix < seq_ix < rb_max_ix:
                mtext[seq_ix] = ".."
                modified = True
        if modified:
            diff = len(l_brace_ixl) - len(r_brace_ixl)
            for l_brace_ix in l_brace_ixl[diff:]:
                mtext[l_brace_ix] = "{"
            for r_brace_ix in r_brace_ixl:
                mtext[r_brace_ix] = "}"

    return "".join(mtext)


@events.on_transform_command
def main(cmd, **_):
    transform_state = _track_transform_input(cmd)
    lst_cmd = XSH.env.get("XONTRIB_BREXP_STATE_LST_CMD")
    lst_result = XSH.env.get("XONTRIB_BREXP_STATE_LST_RESULT")
    cmds = XSH.env.get(
        "XONTRIB_BREXP_STATE_LST_CMDS", SizedDict(maxsize=3)
    )
    if DEBUG:
        with open(DEBUG, "a") as f:
            print(datetime.datetime.now(), file=f)
            print(f"{cmd=}\n{cmds=}", file=f)

    if lst_result:
        if lst_cmd == cmd:
            if DEBUG:
                with open(DEBUG, "a") as f:
                    print(f"{lst_result=}\n", file=f)
            _record_transform(transform_state, cmd, lst_result)
            return lst_result
        # (lst_cmd != cmd and lst_result is not None)
        else:
            # When xonsh makes additional calls,
            # we don't modify if 'lst_result' exists.
            if DEBUG:
                with open(DEBUG, "a") as f:
                    print("'return None' (1)\n", file=f)
            return None
    # 'lst_result' is empty
    else:
        # old results must not be returned unconditionally!
        # So '\\{a..d}' won't return on the second pass
        # if '{a..d}' is present in the cache.
        # hence: return a cached result only if last result is 'None'
        result = cmds.get(cmd)

        if result is not None:
            if DEBUG:
                with open(DEBUG, "a") as f:
                    print(f"{result=}\n", file=f)

            _record_transform(transform_state, cmd, result)
            return result

        # else
        # Found nothing in mem. Continue normal execution.

    XSH.env.update(XONTRIB_BREXP_STATE_LST_CMD=cmd)

    o = XSH.env.get("XONTRIB_BREXP_STATE_OPT")
    assert isinstance(o, Options)
    if DEBUG:
        with open(DEBUG, "a") as f:
            print(f"{o}\n", file=f)

    if not (o.l_brace in cmd and o.r_brace in cmd):
        if DEBUG:
            with open(DEBUG, "a") as f:
                print("'return None' (2)\n", file=f)
        return None

    assert lst_result is None
    words = tokenize_command(cmd, options=o)

    if DEBUG:
        with open(DEBUG, "a") as f:
            print(f"tokenize_output:\n{words}\n", file=f)

    final_tokens = []
    transformed = False

    for word_segments in words:
        if len(word_segments) == 1 and word_segments[0][1] == "comment":
            final_tokens.append(word_segments[0][0])
            continue

        if not any(
            o.l_brace in seg[0] and o.r_brace in seg[0]
            for seg in word_segments
            if seg[1] != "quoted"
        ):
            final_tokens.append("".join(seg[0] for seg in word_segments))
            continue

        segment_options = []
        for text, stype in word_segments:
            if stype == "comment" or stype == "quoted":
                segment_options.append([text])
            else:
                if o.l_brace in text and o.r_brace in text:
                    transformed = True
                    if o.engine == "built-in":
                        expanded = engine_expand(text, o)
                        decoded = expanded
                    else:
                        translated = translate(text, o)
                        expanded = engine_expand(translated, o)
                        decoded = decode(expanded)

                    if DEBUG:
                        if o.engine == "built-in":
                            with open(DEBUG, "a") as f:
                                print(f"{text=}\n{decoded=}", file=f)
                        else:
                            with open(DEBUG, "a") as f:
                                print(
                                    f"{text=}",
                                    f"{translated=}",
                                    f"{expanded=}",
                                    f"{decoded=}",
                                    file=f,
                                )

                    segment_options.append(decoded)
                else:
                    segment_options.append([text])

        final_tokens.extend(segment_options[0])

    if transformed:
        result = " ".join(final_tokens)

        if DEBUG:
            with open(DEBUG, "a") as f:
                print(f"{result=}\n", file=f)

        XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=result)

        cmds[cmd] = result

        XSH.env.update(XONTRIB_BREXP_STATE_LST_CMDS=cmds)

        _record_transform(transform_state, cmd, result)
        return result


def _track_transform_input(cmd):
    global _TRANSFORM_STATE

    if _TRANSFORM_STATE is None:
        _TRANSFORM_STATE = {
            "original_cmd": cmd,
            "last_cmd": cmd,
            "input_by_output": {},
            "expanded": False,
        }
        return _TRANSFORM_STATE

    state = _TRANSFORM_STATE
    if state["last_cmd"] != cmd:
        state["input_by_output"][cmd] = state["last_cmd"]
    state["last_cmd"] = cmd
    return state


def _record_transform(state, input_cmd, output_cmd):
    if input_cmd != output_cmd:
        state["input_by_output"][output_cmd] = input_cmd
        state["expanded"] = True
    state["last_cmd"] = output_cmd


def _resolve_original_command(command, state):
    seen = set()
    while command in state["input_by_output"] and command not in seen:
        seen.add(command)
        command = state["input_by_output"][command]
    if command != state["original_cmd"]:
        return state["original_cmd"]
    return command


@events.on_precommand
def _capture_history_input(cmd, **_):
    state = _TRANSFORM_STATE
    if state is None or not state["expanded"]:
        return

    if state["last_cmd"] != cmd:
        state["input_by_output"][cmd] = state["last_cmd"]
    original_cmd = _resolve_original_command(cmd, state)
    _preserve_history_input(original_cmd)


def _preserve_history_input(original_cmd):
    global _HISTORY_APPEND_PATCH

    history = XSH.history
    if history is None or not history.remember_history:
        return

    if (
        _HISTORY_APPEND_PATCH is not None
        and _HISTORY_APPEND_PATCH["history"] is history
        and _HISTORY_APPEND_PATCH["original_cmd"] == original_cmd
    ):
        return

    _restore_history_append()
    append = history.append
    patch = {
        "history": history,
        "append": append,
        "original_cmd": original_cmd,
    }

    def append_original_input(command):
        _restore_history_append()
        command = command.copy()
        command["inp"] = patch["original_cmd"]
        return append(command)

    patch["wrapper"] = append_original_input
    history.append = append_original_input
    _HISTORY_APPEND_PATCH = patch


def _restore_history_append():
    global _HISTORY_APPEND_PATCH

    if _HISTORY_APPEND_PATCH is None:
        return

    patch = _HISTORY_APPEND_PATCH
    history = patch["history"]
    if history.append is patch["wrapper"]:
        history.append = patch["append"]
    _HISTORY_APPEND_PATCH = None


# @events.on_pre_prompt - doesn't work here!
# @events.on_postcommand
@events.on_pre_prompt_format
def _on_postcommand(**kw):
    """
    resets expansion state and pending history interception
    """
    global _TRANSFORM_STATE

    _restore_history_append()
    _TRANSFORM_STATE = None
    XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=None)
    # XSH.env.update(XONTRIB_BREXP_STATE_LST_CMD=None)


# @events.on_pre_cmdloop and @events.on_post_init
# run once per new session, after init
# @events.on_post_init
@events.on_pre_cmdloop  # testing
def _on_post_init(**kw):
    """
    loads settings from config and
    resets state in nested sessions
    """
    global _TRANSFORM_STATE

    _restore_history_append()
    _TRANSFORM_STATE = None
    XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=None)
    # XSH.env.update(XONTRIB_BREXP_STATE_LST_CMD=None)

    load_env()

    if DEBUG:
        with open(DEBUG, "w") as f:
            print("", end="", file=f)


def _on_precommand_debug(cmd):
    with open(DEBUG, "a") as f:
        print(f"@events.on_precommand {cmd=}\n{'=' * 60}", file=f)


if DEBUG:
    XSH.builtins.events.on_precommand(_on_precommand_debug)


def _unload_xontrib_(xsh):
    global _TRANSFORM_STATE

    _restore_history_append()
    _TRANSFORM_STATE = None
    events.on_transform_command.discard(main)
    events.on_precommand.discard(_capture_history_input)
    events.on_pre_prompt_format.discard(_on_postcommand)
    events.on_pre_cmdloop.discard(_on_post_init)
    events.on_precommand.discard(_on_precommand_debug)
    if xsh.env is not None:
        xsh.env.update(XONTRIB_BREXP_STATE_LST_RESULT=None)
