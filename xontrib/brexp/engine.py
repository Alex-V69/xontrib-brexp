#!/usr/bin/env python3
r"""
Implement brace expansion for Python.

Features:
* Numeric and character ranges (e.g., {00..15}, {A..D})
* Nested braces
"""

import sys

from xontrib.brexp.lib import Options

options = Options()


def expand_range_option(option_text, seq=options.seq):
    if seq not in option_text:
        return None

    parts = option_text.split(seq)
    if len(parts) == 2:
        start_str, end_str = parts
        step = 1
    elif len(parts) == 3:
        start_str, end_str, step_str = parts
        try:
            step = int(step_str)
        except ValueError:
            return None
    else:
        return None

    try:
        start_val = int(start_str)
        end_val = int(end_str)
    except ValueError:
        start_val = None
        end_val = None

    if start_val is not None and end_val is not None:
        zero_pad = False
        width = 0
        if (start_str.startswith("0") and len(start_str) > 1) or (
            end_str.startswith("0") and len(end_str) > 1
        ):
            zero_pad = True
            width = max(
                len(start_str.lstrip("-")), len(end_str.lstrip("-"))
            )
            if start_str.startswith("-") or end_str.startswith("-"):
                width = max(len(start_str), len(end_str))

        if start_val <= end_val:
            if step <= 0:
                step = 1
            vals = range(start_val, end_val + 1, step)
        else:
            if step <= 0:
                step = 1
            vals = range(start_val, end_val - 1, -step)

        result = []
        for v in vals:
            if zero_pad:
                if v < 0:
                    result.append(f"-{abs(v):0{width - 1}d}")
                else:
                    result.append(f"{v:0{width}d}")
            else:
                result.append(str(v))
        return result

    if (
        len(start_str) == 1
        and len(end_str) == 1
        and start_str.isalpha()
        and end_str.isalpha()
    ):
        if start_str.isupper() != end_str.isupper():
            return None
        start_code = ord(start_str)
        end_code = ord(end_str)
        if start_code <= end_code:
            if step <= 0:
                step = 1
            codes = range(start_code, end_code + 1, step)
        else:
            if step <= 0:
                step = 1
            codes = range(start_code, end_code - 1, -step)
        return [chr(c) for c in codes]

    return None


def unescape_brace_content(s, escape=options.escape):
    r"""
    Removes protective backslashes from escaped characters
    in expansion results. e.g.,
    \# -> #, \, -> ,, \{ -> {, \} -> }, \\ -> \
    """
    i = 0
    n = len(s)
    res = []
    while i < n:
        if s[i] == escape and i + 1 < n:
            res.append(s[i + 1])
            i += 2
        else:
            res.append(s[i])
            i += 1
    return "".join(res)


def expand_brace_string(s, o=options):
    seq_len = len(o.seq)
    unbc = unescape_brace_content

    def parse_braces(text, current_depth=0):
        i = 0
        n = len(text)
        result_parts = []

        while i < n:
            if text[i] == o.escape and i + 1 < n:
                result_parts.append(("literal", text[i : i + 2]))
                i += 2
                continue

            if text[i] == o.l_brace:
                depth = 1
                seen_comma = None
                seen_seq = None
                start = i
                i += 1
                while i < n and depth > 0:
                    if text[i] == o.escape and i + 1 < n:
                        i += 2
                        continue
                    if text[i] == o.l_brace:
                        depth += 1
                    elif text[i] == o.r_brace:
                        depth -= 1
                    elif not seen_comma or not seen_seq:
                        if text[i] == o.comma:
                            seen_comma = True
                        elif (
                            i + seq_len - 1 < n
                            and text[i : i + seq_len] == o.seq
                        ):
                            seen_seq = True
                    i += 1

                if depth > 0 or (not seen_comma and not seen_seq):
                    result_parts.append(
                        ("literal", text[start : start + 1])
                    )
                    i = start + 1
                    continue

                end = i
                inner = text[start + 1 : end - 1]
                # print(f"{inner=}")

                range_res = expand_range_option(inner, seq=o.seq)
                # [TODO] use len() on the result to count expansions
                if range_res is not None:
                    unescaped = [
                        unbc(r, escape=o.escape) for r in range_res
                    ]
                    result_parts.append(("options", unescaped))
                elif seen_seq and not seen_comma:
                    result_parts.append(("literal", text[start:end]))
                else:
                    options = split_top_level_commas(inner)
                    expanded_options = []
                    for opt in options:
                        sub_range = expand_range_option(opt, seq=o.seq)
                        # [TODO] use len() on the result
                        # to count expansions
                        if sub_range is not None:
                            unescaped = [
                                unbc(r, escape=o.escape) for r in sub_range
                            ]
                            expanded_options.extend(unescaped)
                        else:
                            # print(f"{opt=}")
                            sub_parts = parse_braces(
                                opt, current_depth + 1
                            )
                            if (
                                sub_parts
                                and sub_parts[0][0] == "options"
                                and len(sub_parts[0][1]) == 1
                            ):
                                part_wb = (
                                    o.l_brace
                                    + sub_parts[0][1][0]
                                    + o.r_brace
                                )
                                sub_parts[0][1][0] = part_wb
                            expanded_options.extend(combine(sub_parts))
                    result_parts.append(("options", expanded_options))
            else:
                start = i
                while i < n:
                    if text[i] == o.escape or text[i] == o.l_brace:
                        break
                    i += 1
                result_parts.append(("literal", text[start:i]))
        return result_parts

    def split_top_level_commas(text):
        parts = []
        current = []
        depth = 0
        i = 0
        n = len(text)
        while i < n:
            char = text[i]
            if char == o.escape and i + 1 < n:
                current.append(char)
                current.append(text[i + 1])
                i += 2
                continue
            if char == o.l_brace:
                depth += 1
                current.append(char)
            elif char == o.r_brace:
                if depth > 0:
                    depth -= 1
                current.append(char)
            elif char == o.comma and depth == 0:
                parts.append("".join(current))
                current = []
            else:
                current.append(char)
            i += 1
        parts.append("".join(current))
        return parts

    def combine(parts_list):
        if not parts_list:
            return [""]
        first_type, first_vals = parts_list[0]
        rest_combinations = combine(parts_list[1:])

        if first_type == "literal":
            # Unescape literal parts as well
            lit_val = unescape_brace_content(first_vals, escape=o.escape)
            return [lit_val + combo for combo in rest_combinations]
        else:
            res = []
            for val in first_vals:
                for combo in rest_combinations:
                    res.append(val + combo)
            return res

    parts = parse_braces(s, current_depth=0)
    return combine(parts)


def validate(o):
    error = ""
    if len(set((o.l_brace, o.r_brace, o.comma, o.seq, o.escape))) != 5:
        error = "brexp: Every brexp control symbol must be unique.\n"
        sys.stderr.write(error)
    if (
        " "
        in (
            combined := (
                o.l_brace + o.r_brace + o.comma + o.seq + o.escape
            )
        )
        or "\t" in combined
    ):
        error = (
            "brexp: Every brexp control symbol "
            "must not contain spaces or tabs.\n"
        )
        sys.stderr.write(error)
    if any(
        len(i) != 1 for i in (o.l_brace, o.r_brace, o.comma, o.escape)
    ) or not (3 > len(o.seq) > 0):
        error = (
            "brexp: Every brexp control symbol must be"
            "1 character long and brexp sequence symbol must be"
            "1 or 2 characters long.\n"
        )
        sys.stderr.write(error)
    return error


def main(args_=None):
    import optparse

    p = optparse.OptionParser()
    ao = p.add_option
    ao("-l", "--l_brace", default=options.l_brace)
    ao("-r", "--r_brace", default=options.r_brace)
    ao("-c", "--comma", default=options.comma)
    ao("-s", "--seq", default=options.seq)
    ao("-e", "--escape", default=options.escape)
    ao("-m", "--max_exp", type="int", default=options.max_exp)
    o, args = p.parse_args(args=args_)

    if len(args) > 1:
        text = " ".join(args)
    elif len(args) == 0:
        sys.exit("Nothing to do here...\n")
    else:
        text = args[0]

    error = validate(o)

    if error:
        sys.stderr.write("brexp: Using default settings\n")
        o = Options()
    else:
        opt = vars(o)
        assert isinstance(opt, dict)
        o = options._replace(**opt)

    comma_len = len(o.comma)
    seq_len = len(o.seq)

    if (
        o.l_brace in text
        and o.r_brace in text
        and (
            o.comma in text[comma_len:-comma_len]
            or o.seq in text[seq_len:-seq_len]
        )
    ):
        result = expand_brace_string(text, o)
        print(" ".join(result))
    else:
        print(text)


if __name__ == "__main__":
    main(sys.argv)
