# Contributing to MASCHERA

Thank you for looking. MASCHERA is maintained by one person, and most of the
code was written with Claude Code (see «How it was written» in the README).
Bug reports are the most useful contribution.

## Reporting a problem

- **Security issues:** please do not open a public issue. Use private
  vulnerability reporting on GitHub, as described in `SECURITY.md`.
- **A leak** (personal data that stayed readable): open an issue with a
  **made-up** example that shows it. Never paste real documents or real
  personal data, not even partly.
- **Anything else:** an issue with the version you downloaded, the package
  (AppImage, Flatpak, Windows, macOS, Docker) and the steps that lead to it.

## Pull requests

Pull requests are read, but not merged on GitHub. The public repository is
generated from the maintainer's working tree; a change that is accepted is
taken over there and comes back with the next release, with credit in the
changelog. Small, focused changes with a test have the best chance.

## Setting up

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pip install --no-deps -r requirements-pdf.txt
```

The model is not in the repository. «The model» in the README says where it
lives; its checksums are in `packs/ch/modell.json`. Start the service with
`python3 app/serve.py --model runs/ch-v74b`.

## Where things are

- `app/serve.py` builds the Flask service; the endpoints live in
  `app/dienst_*.py`, the desktop window in `app/fenster*.py`.
- `app/static/` is the interface: `index.html`, `maschera.css` and the
  scripts in `app/static/js/` (native ES modules, no bundler).
- `core/` is the recognition chain and everything it needs; the document
  readers are the package `core/dokumente/`.
- `packs/` holds one directory per country pack. `packs/ch/` is the only
  one today; code asks `packs.load_pack()` instead of naming it
  (`tests/test_pack.py` enforces this).
- `tools/paket/` builds the packages. Dependencies come from the hash-locked
  lists in `tools/paket/sperre/`; after changing a `requirements-*.txt`,
  run `fish tools/paket/sperren.fish` to regenerate them.

## Checks

```sh
python3 tools/run_tests.py
uvx ruff==0.17.1 check .
```

ruff runs in the version the workflow pins. Beyond plain errors it checks
Bugbear (`B`), Pylint errors (`PLE`), broad `except` clauses (`BLE001`) and
type annotations on every signature in `app/`, `core/` and `packs/`
(`ANN`); `pyproject.toml` says why each rule is there. mypy checks that the
annotations fit together (`tests/test_typen.py`, skipped without mypy). The
interface logic is tested with Node: `node tests/test_oberflaeche.js`, and
ESLint checks the scripts (`npx --yes eslint@10.16.0 -c tools/eslint.config.mjs`,
run by `tests/test_jslint.py`).

Without the model and without the built name lists, some checks report
themselves as **skipped**. A skipped check has checked nothing; the runner
says so in its output.

`--nur WORD` runs only the checks whose name or path contains WORD,
`--streng` turns a skipped check into a failure, and `--abdeckung` measures
coverage of `app`, `core` and `packs` (needs `coverage` from
`requirements-dev.txt`).

## Ground rules in the code

- **The order in `packs/ch/taxonomy.yaml` is a contract.** New tags are
  appended, never inserted or reordered.
- **Nothing is written** except the user's own settings in
  `~/.config/maschera/`, and only on an explicit command.
- **No `innerHTML` with data from the server**, no `eval`, no inline scripts.
- **No network access** except the cases named in `specs/13_sicherheit.md`
  (in English: [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md)).
- **Unknown language is an error**, never a silent fallback to German.
- **A leak weighs more than over-masking.**
- **Comments explain why the code is as it is today.** History belongs in
  `CHANGELOG.md` and Git.
- Every new check belongs to a requirement in `specs/`
  (`tests/test_specs.py` enforces this).

The code, its comments and the requirements catalog (`specs/`) are written in
German and stay German. What faces outward is also in English: the README,
`SECURITY.md`, this guide and the threat model. Issues and pull requests in
English, German, French or Italian are welcome.
