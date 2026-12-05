import bracex
import pytest

# sys.path.insert(0, os.path.dirname(__file__))
from xonsh.built_ins import XSH

from xontrib.brexp import _on_postcommand, load_env
from xontrib.brexp import main as brexp_fn

# if not XSH.env:
#     from xonsh.main import setup
#
#     setup(argv=[])


@pytest.fixture(autouse=True)
def setup_xonsh_env():
    """Ensure clean environment state before each test."""
    if XSH.env:
        XSH.env["XONTRIB_BREXP_STATE_LST_RESULT"] = None
        load_env(
            l_brace="{",
            r_brace="}",
            comma=",",
            seq="..",
            escape="\\",
            engine="built-in",
            max_exp=0,
        )

    yield

    _on_postcommand()
    if XSH.env:
        XSH.env["XONTRIB_BREXP_STATE_LST_RESULT"] = None


# ==========================================
# 1. Basic Comma Expansions
# ==========================================
def test_basic_comma_expansion():
    assert brexp_fn("echo {foo,bar,baz}") == "echo foo bar baz"


def test_basic_comma_expansion_2():
    assert brexp_fn("echo a{d,c,b}e") == "echo ade ace abe"


# ==========================================
# 2. Numeric and Character Ranges
# ==========================================
def test_numeric_ranges():
    assert brexp_fn("echo {1..3}") == "echo 1 2 3"


def test_numeric_ranges_2():
    assert (
        brexp_fn("echo file_{00..03}")
        == "echo file_00 file_01 file_02 file_03"
    )


def test_character_ranges():
    assert brexp_fn("echo dir_{A..D}") == "echo dir_A dir_B dir_C dir_D"


# ==========================================
# 3. Nested Braces
# ==========================================
def test_nested_braces():
    assert brexp_fn("echo {a,{b,c},d}") == "echo a b c d"


def test_max_nesting_exception():
    load_env(engine="bracex", max_exp=3)
    with pytest.raises(
        bracex.ExpansionLimitException,
        match="Brace expansion has exceeded the limit of 3",
    ):
        brexp_fn("echo {a,{b,{c,d}}}")


# ==========================================
# 4. String Literal & F-String Protection & Merging
# ==========================================
def test_string_literal_protection():
    assert brexp_fn('echo "no{expand,here}"') is None


def test_string_literal_protection_2():
    assert brexp_fn('echo r"no{expand,here}"') is None


def test_fstring_and_literal_merging():
    assert (
        brexp_fn(r"echo f\"{tst}{A,B}_\"") == r'echo f"{tst}A_" f"{tst}B_"'
    )


def test_fstring_and_literal_merging_2():
    assert (
        brexp_fn(r"echo f\"{1..3}{tst}\"")
        == 'echo f"1{tst}" f"2{tst}" f"3{tst}"'
    )


def test_fstring_and_literal_merging_3():
    assert (
        brexp_fn(r"echo f\"{tst}{1..3}{tst}\"")
        == 'echo f"{tst}1{tst}" f"{tst}2{tst}" f"{tst}3{tst}"'
    )


def test_fstring_and_literal_merging_4():
    assert (
        brexp_fn(r"echo f\"{tst}\ {1..3}\ end\"")
        == 'echo f"{tst} 1 end" f"{tst} 2 end" f"{tst} 3 end"'
    )


# ==========================================
# 5. Comments and Unchanged Commands
# ==========================================
def test_comments_untouched():
    cmd = "echo hello # {this,is,brace} expansion"
    assert brexp_fn(cmd) is None


def test_no_braces_unchanged():
    cmd = "ls -la /tmp"
    assert brexp_fn(cmd) is None


# ==========================================
# 6. Special characters
# ==========================================
def test_special_chars():
    cmd = r"echo \"{\\,\#,\ ,\,,\{,\},\\\",\\\'}\""
    assert brexp_fn(cmd) == r'echo "\" "#" " " "," "{" "}" "\"" "\'"'


# ==========================================
# 7. paths
# ==========================================
def test_paths():
    cmd = "echo {,/usr}/bin/*"
    assert brexp_fn(cmd) == "echo /bin/* /usr/bin/*"


def test_paths_2():
    cmd = "echo `{,/usr}/bin/.*`"
    assert brexp_fn(cmd) == "echo `/bin/.*` `/usr/bin/.*`"


def test_paths_3():
    cmd = "echo g`{,/usr}/bin/*`"
    assert brexp_fn(cmd) == "echo g`/bin/*` g`/usr/bin/*`"


def test_paths_4():
    cmd = r"echo f\'{,/usr}/{var}/\'"
    assert brexp_fn(cmd) == r"echo f'/{var}/' f'/usr/{var}/'"


def test_paths_5():
    cmd = r"echo f`{,/usr}/{var}/.*`"
    assert brexp_fn(cmd) == "echo f`/{var}/.*` f`/usr/{var}/.*`"


def test_paths_6():
    cmd = r"echo fg`{,/usr}/{var}/*`"
    assert brexp_fn(cmd) == "echo fg`/{var}/*` fg`/usr/{var}/*`"


# ==========================================
# 7. alt. control characters
# ==========================================
def test_alt_ctrl_chars():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )

    assert brexp_fn("echo {foo,bar,baz}") is None


def test_alt_ctrl_chars_2():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo <foo|bar|baz>") == "echo foo bar baz"


def test_alt_ctrl_chars_3():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo a{d,c,b}e") is None


def test_alt_ctrl_chars_4():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo a<d|c|b>e") == "echo ade ace abe"


def test_alt_ctrl_chars_5():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo file_{00..03}") is None


def test_alt_ctrl_chars_6():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert (
        brexp_fn("echo file_<00..03>")
        == "echo file_00 file_01 file_02 file_03"
    )


def test_alt_ctrl_chars_7():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo {1..3}") is None


def test_alt_ctrl_chars_8():
    load_env(
        l_brace="<",
        r_brace=">",
        comma="|",
        seq="..",
        escape="\\",
        engine="built-in",
        max_exp=0,
    )
    assert brexp_fn("echo <1..3>") == "echo 1 2 3"
