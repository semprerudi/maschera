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
`python3 app/serve.py --model runs/ch-v71f`.

## Checks

```sh
python3 tools/run_tests.py
ruff check
```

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
- **No network access** except the cases named in `specs/13_sicherheit.md`.
- **Unknown language is an error**, never a silent fallback to German.
- **A leak weighs more than over-masking.**
- Every new check belongs to a requirement in `specs/`
  (`tests/test_specs.py` enforces this).

The code and the requirements catalog (`specs/`) are written in German;
issues and pull requests in English, German, French or Italian are welcome.
