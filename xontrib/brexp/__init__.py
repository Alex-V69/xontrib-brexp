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
from pprint import pformat as ppfmt

from xonsh.built_ins import XSH
from xonsh.events import events

from xontrib.brexp.lib import Options, SizedDict

__all__ = ()
__version__ = "1.1.1"

DEBUG = ""
NORM = string.digits + string.ascii_letters
SPECIAL = "_{}.,\\"
O = Options()  # ruff: ignore[E741]
bracex = None
expand_brace_string = None
engine_expand = None
datetime = None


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
            start = i
            while i < n and text[i].isspace():
                i += 1
            words.append([(text[start:i], "space")])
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


NORM = string.digits + string.ascii_letters


def encode(s: str, o=O):
    if len(s) == 1:
        if o.engine == "bracex":
            # SPECIAL = "_{}.,\\"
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


def merge_tokens(toks: list, o=O) -> list:
    """Merge each 'normal' or 'quoted' element
    into a single 'normal' element.
    If expansion is possible, return merged result, else return None.
    """

    def escape_brace_chars(text: str) -> str:
        m = len(text)
        i = 0
        mtext = []
        control_chars = set(
            [o.l_brace, o.r_brace, o.comma, o.seq[0], o.seq[-1], o.escape]
        )
        while i < m:
            if text[i] in control_chars:
                mtext.append(o.escape + text[i])
            else:
                mtext.append(text[i])
            i += 1
        return "".join(mtext)

    result = []
    brace_els = []
    q_prefix = set()
    elements_to_find = set((o.l_brace, o.comma, o.seq, o.r_brace))
    for e in toks:
        # [TODO] I don't think it's ever possible to have a 'comment' here.
        if e[1] == "comment":
            result.append(e)
        elif e[1] == "quoted":
            quoted = e[0]
            for i, c in enumerate(quoted):  # ruff: ignore[B007]
                if c not in "\"'":
                    q_prefix |= set(c)
                    continue
                break
            prefixless = quoted[i:]
            i = 1
            while quoted[i] in "\"'" and quoted[i] == quoted[-(i + 1)]:
                assert i <= 3
                i += 1
                if i >= 3:
                    break
            unquoted = prefixless[i:-i]
            brace_els.append((escape_brace_chars(unquoted), "unquoted"))
        else:
            length = len(e[0])
            index = 0
            while index < length:
                char = e[0][index]
                if char == o.escape:
                    index += 2
                    continue
                elif len(elements_to_find) == 4:
                    if char == o.l_brace:
                        elements_to_find = elements_to_find - set(
                            (o.l_brace,)
                        )
                elif 3 > len(elements_to_find) > 0:
                    if char == o.r_brace:
                        elements_to_find = elements_to_find - set(
                            (o.r_brace,)
                        )
                elif 4 > len(elements_to_find) > 1:
                    if char == o.comma:
                        elements_to_find = elements_to_find - set(
                            (o.comma,)
                        )
                    elif length >= 4 + len(o.seq):
                        seq_start = e[0].find(o.seq)
                        if (
                            seq_start != -1
                            and seq_start >= 2
                            and len(e[0][seq_start + o.seq_len :]) >= 2
                        ):
                            elements_to_find = elements_to_find - set(
                                (o.seq,)
                            )
                            index += o.seq_len
                            continue
                index += 1
            brace_els.append(e)

    if elements_to_find and elements_to_find & set((o.l_brace, o.r_brace)):
        return None
    else:
        merged = "".join(q_prefix)
        # merged = '"' + merged
        merged = merged + '"'
        for e in brace_els:
            merged = merged + e[0]
        merged = merged + '"'
        # [TODO] remove along with the 'comment' for-branch
        assert len(result) == 0
        result.append((merged, "normal"))
    return result


@events.on_transform_command
def main(cmd, **_):
    lst_cmd = XSH.env.get("XONTRIB_BREXP_STATE_LST_CMD")
    lst_result = XSH.env.get("XONTRIB_BREXP_STATE_LST_RESULT")
    cmds = XSH.env.get(
        "XONTRIB_BREXP_STATE_LST_CMDS", SizedDict(maxsize=3)
    )
    if DEBUG:
        with open(DEBUG, "a") as f:
            print(datetime.datetime.now(), file=f)
            print(f"cmd: {ppfmt(cmd)}\ncmds: {ppfmt(cmds)}", file=f)

    if lst_result:
        if lst_cmd == cmd:
            if DEBUG:
                with open(DEBUG, "a") as f:
                    print(f"{lst_result=}\n", file=f)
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

            _disable_history()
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

    ###############################################################
    # Stop and exit if '!' goes before a brace expansion candidate.
    ix = cmd.find("!")
    if ix != -1:
        found = True
        for c in cmd[: ix + 2]:
            if c in "\"'([":
                found = False
        if found is True:
            return None
    ###############################

    words = tokenize_command(cmd, options=o)

    if DEBUG:
        with open(DEBUG, "a") as f:
            print(f"tokenize_output:\n{ppfmt(words)}\n", file=f)

    final_tokens = []
    transformed = False
    # for each list in words
    for word_segments in words:
        # each comment tuple has its own list even if it was
        # directly adjacent to a tuple of another type, hence len == 1.
        if len(word_segments) == 1 and word_segments[0][1] == "comment":
            final_tokens.append(word_segments[0][0])
            continue
        if len(word_segments) == 1 and word_segments[0][1] == "space":
            final_tokens.append(word_segments[0][0])
            continue

        if len(word_segments) > 1:
            merged = merge_tokens(word_segments, o=o)
            if merged is not None:
                word_segments = merged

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

                    # segment_options.append(decoded)
                    segment_options.append([" ".join(decoded)])
                else:
                    segment_options.append([text])

        if DEBUG:
            with open(DEBUG, "a") as f:
                print(
                    f"segment_options: {ppfmt(segment_options)}\n", file=f
                )
        final_tokens.extend(segment_options[0])

    if transformed:
        # result = " ".join(final_tokens)
        result = "".join(final_tokens)

        if DEBUG:
            with open(DEBUG, "a") as f:
                print(f"{result=}\n", file=f)

        XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=result)

        cmds[cmd] = result

        XSH.env.update(XONTRIB_BREXP_STATE_LST_CMDS=cmds)

        _disable_history()
        return result


def _disable_history():
    """
    if history is enabled disables it and sets state
    """
    hist = XSH.history
    if hist.remember_history:
        XSH.env.update(XONTRIB_BREXP_STATE_RESTORE_HISTORY=True)
        hist.remember_history = False


# @events.on_pre_prompt - doesn't work here!
@events.on_pre_prompt_format
def _on_postcommand(**kw):
    """
    resets state and enables history again after prompt returns
    """
    XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=None)
    # XSH.env.update(XONTRIB_BREXP_STATE_LST_CMD=None)

    if XSH.env.get("XONTRIB_BREXP_STATE_RESTORE_HISTORY"):
        XSH.history.remember_history = True
        XSH.env.update(XONTRIB_BREXP_STATE_RESTORE_HISTORY=False)


# This doesn't fire after exception:
@events.on_postcommand
def _on_postcommand(
    cmd: str, rtn: int, out: str or None, ts: list
) -> None:
    """
    resets state and enables history again after prompt returns
    """

    orig = XSH.env.get("XONTRIB_BREXP_STATE_LST_CMD")
    if XSH.env.get("XONTRIB_BREXP_STATE_RESTORE_HISTORY"):
        XSH.history.remember_history = True
        XSH.env.update(XONTRIB_BREXP_STATE_RESTORE_HISTORY=False)
        hist = XSH.history
        hist.append(
            dict(inp=(orig.strip() or cmd), rtn=rtn, out=out, ts=ts)
        )


# @events.on_pre_cmdloop and @events.on_post_init
# run once per new session, after init
# [TODO] check if one of them fires in non-interactive sessions
@events.on_pre_cmdloop
def _on_post_init(**kw):
    """
    loads settings from config and
    resets state in nested sessions
    """
    XSH.env.update(XONTRIB_BREXP_STATE_LST_RESULT=None)
    # XSH.env.update(XONTRIB_BREXP_STATE_LST_CMD=None)

    load_env()

    if DEBUG:
        with open(DEBUG, "w") as f:
            print("", end="", file=f)


def _on_precommand(cmd):
    if DEBUG:
        with open(DEBUG, "a") as f:
            print(f"@events.on_precommand {cmd=}\n{'=' * 60}", file=f)


if DEBUG:
    XSH.builtins.events.on_precommand(_on_precommand)


# These don't fire after exception:
# @events.on_precommand
# @events.on_postcommand


# These fire after exception:
# @events.on_pre_prompt_format
# @events.on_pre_prompt
