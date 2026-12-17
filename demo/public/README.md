# The two files the public package builds for itself

`demo/make_site.py` writes a self-contained package into `public-site/`, and two files in it are
Python programs of their own: `src/check_style.py`, the style gate, and `src/build.py`, the build
that turns the template and the data into `index.html`. The public repository has to be able to
build and check itself without this repository, so those two cannot be imports; they have to be
real files in the package.

They used to be written as string literals inside `make_site.py`, which meant two whole programs
living inside another program's source, with their quoting escaped a level deep and no editor or
test able to read them as code. They are templates here instead (D96). The output is unchanged:
`tools/check_site.py` compares `public-site/` against a fresh build on every run of
`python3 tools/check.py`, so a change here that alters the package fails the build until
`public-site/` is rebuilt and committed with it.

| File | Placeholder | Filled with |
| --- | --- | --- |
| `check_style.py.in` | `{{FLATTEN}}` | `demo/style/flatten.py` from `KEYS=` onward |
| | `{{CHECKS}}` | `demo/style/lint.py` from `VERB=` onward, with the key check rewritten |
| `build.py.in` | `{{HEAD}}` | `HEAD` from `demo/build.py`, as a Python literal |

The cut points are checked when the package is built: `make_site.py` fails loudly if a marker it
cuts on has moved, or if the one line it rewrites is not found exactly once. So a change to
`flatten.py` or `lint.py` either carries into the package or stops the build. It is never
silently dropped.
