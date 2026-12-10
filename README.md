<p align="center">
  <h1>xontrib-brexp</h1>
  <p>Configurable brace expansion for the <a href="https://xon.sh/">xonsh</a> shell.</p>
</p>

`xontrib-brexp` brings customizable brace expansion to `xonsh`, letting you expand ranges, lists, paths, and expressions with your own delimiters, escape characters, and expansion engines.

## Installation

Install the package with `xpip`:

```xsh
 xpip install -U git+https://github.com/Alex-V69/xontrib-brexp
 # or from GitHub:
 xpip install xontrib-brexp
```

Then load it in your `xonsh` configuration (`~/.xonshrc`):

```python3
 xontrib load brexp
```

## Usage

### Sequences, paths, and suffixes

```sh
 echo file_{001..111..50}
file_001 file_051 file_101
```

```sh
 echo $HOME/{.local,.config}/xon*
/home/user/.local/xonsh-env /home/user/.config/xonsh
```

```sh
 touch "file 1.py"
 cp "file 1".py{,.bak}
```

### Expanding inside Python expressions

`brexp` expands what you give it—whether that becomes multiple arguments or repeated statements:

```sh
 # Calls print() with 4 arguments: print( 1, 2, 3, 4 )
 print( {1..4}, )
```

```sh
 # Calls print() 4 times: print(1); print(2); print(3); print(4);
 print({1..4});
```

### Spaces and escaping

Whitespace is significant to `brexp` because it uses spaces to determine expression boundaries. To include spaces inside an expansion, escape them with `brexp`'s escape character (`\` by default):

```sh
 dict( {a..f}=True,\  )
 # {'a': True, 'b': True, 'c': True, 'd': True, 'e': True, 'f': True}
```

```sh
 echo var_{a..f}\ = 0
var_a = var_b = var_c = var_d = var_e = var_f = 0
```

## Configuration

Customize delimiters, the escape character, and the expansion engine (`'built-in'`, `'bracex'`, or `'bash'`) via `$XONTRIB_BREXP`:

```python3
$XONTRIB_BREXP = dict(
    l_brace="<",
    r_brace=">",
    comma=";",
    seq=":",
)

# Or update specific keys in the environment:
 @.env.update(XONTRIB_BREXP={"escape": "%"})

# Or reload live without restarting xonsh:
 @.imp.xontrib.brexp.load_env(seq="--")
```

> **Note:** `@.imp.xontrib.brexp.load_env(...)` is the only option above that lets you test changes immediately without restarting `xonsh`.

With custom symbols configured, expressions adapt accordingly:

```sh
 echo /<;usr/>bin/<1:5>.py
/bin/1.py /bin/2.py /bin/3.py /bin/4.py /bin/5.py /usr/bin/1.py /usr/bin/2.py /usr/bin/3.py /usr/bin/4.py /usr/bin/5.py
```

```sh
 echo /[~usr/]bin/[1..5].py
/bin/1.py /bin/2.py /bin/3.py /bin/4.py /bin/5.py /usr/bin/1.py /usr/bin/2.py /usr/bin/3.py /usr/bin/4.py /usr/bin/5.py
```

To use an external engine such as `bracex`, install it in the same environment:

```sh
 xpip install bracex
```

## More Examples

<details>
<summary>Click to expand additional examples</summary>

```xsh
 len([ \"{a..z}\", ])
 # 26
```


What is the best way to set up a project structure? (No, really?) My humbleness won't let me say 'brexp ', but 'brexp' is definitely one of them!

```
 mkdir -p ./{tests,}"/src/my project"
```

```
 touch ./tests/src/"my project"/test_{__index__,engine,lib}.py
```

```
 touch ./src/"my project"/{__index__,engine,lib}.py
```

```
 tree
.
├── src
│   └── my project
│       ├── engine.py
│       ├── __index__.py
│       └── lib.py
└── tests
    └── src
        └── my project
            ├── test_engine.py
            ├── test___index__.py
            └── test_lib.py

6 directories, 6 files
```

If you are a veteran of brace expansion and know how to achieve the same with just two commands, let me know, and I will credit you in your example.


<!-- Add more examples here when ready -->

</details>

## Known Issues & Caveats

* **Buffer size limits:** Expansion runs in a `prompt_toolkit` buffer with a finite capacity. Large expansions can easily hit that limit:

  ```sh
  echo \ {a..z}{a..z}{a..z}
  # Produces several screens of text without empty lines
  ```

  A failsafe to warn or stop before huge expansions is planned for a future release.

* **Python set literals:** Under default settings, comma-separated items inside `{...}` without spaces can collide with brace expansion at the prompt:

  ```python3
  foo = "mystr1"
  bar = "mystr2"
  baz = "mystr3"

  my_collection = {foo,bar,baz}  # SyntaxError when submitted interactively with brexp active

  # Add spaces after commas to avoid collision:
  my_collection = {foo, bar, baz}
  ```

 * **Missing history entries:** Present implementation disables history before it returns the expansion result (if there was something to expand) and re-enables it later. It is not completely intended. It should remove the expansion result only - not the original command. If you know an elegant solution to this problem, please let me know or submit a PR.

## Development
Contributions, bug reports, and suggestions on project structure and best development practices are very welcome—this is my first open-source release, so constructive feedback is always appreciated.

Install and enable [pre-commit](https://github.com/pre-commit/pre-commit) hooks before committing changes:

```sh
 # Install pre-commit hooks and update them.
 pre-commit install
 pre-commit autoupdate

 # You must have pre-commit package manager installed for the commands above to work. Install it if you don't have it yet:
 pipx install pre-commit
 # or:
 uv tool install pre-commit
 # or use your system package manager, e.g.:
 sudo dnf install pre-commit
```

## Credits

This package was created with [xontrib template](https://github.com/xonsh/xontrib-template).

## AI Policy

> "The use of a generative AI tool does not diminish the contributor’s responsibility for the work they submit. Contributors are expected to understand, review, test, and, where appropriate, modify AI-assisted output before submitting it." — *LLM usage in Debian*

---

<p align="center">
  If you find <code>xontrib-brexp</code> useful, consider starring the repo on GitHub and sharing it on <a href="https://x.com/intent/tweet?text=Nice%20xontrib%20for%20the%20xonsh%20shell!&url=https://github.com/Alex-V69/xontrib-brexp" target="_blank">X</a>.
</p>
