# MASCHERA: IT security datasheet

For the IT security and data protection staff of an organisation that wants to run
MASCHERA as a server. As of release 3.1.0. German: [DATENBLATT.md](DATENBLATT.md),
French: [FICHE_TECHNIQUE.md](FICHE_TECHNIQUE.md), Italian: [SCHEDA_TECNICA.md](SCHEDA_TECNICA.md).
The setup is described in [SERVER_SETUP.md](SERVER_SETUP.md).

Every statement here has a check in the code or a source; the IDs in brackets
(`T-…`) are listed in [`specs/erzeugt/testkatalog.md`](../specs/erzeugt/testkatalog.md).
Where this sheet differs from the code or from
[`specs/13_sicherheit.md`](../specs/13_sicherheit.md), the code and chapter 13 apply.

## What MASCHERA does

MASCHERA replaces personal data in a text (names, addresses, AHV numbers, IBAN and
more, 47 kinds) with placeholders such as `[FULLNAME_1]`. The person copies the
masked text into an AI service by hand, pastes the answer back, and MASCHERA restores
the real values. **This is pseudonymisation, not anonymisation:** it can be reversed
through the dictionary, and a value the detection misses goes out with the text. The
person checks the masked text before passing it on.

| | |
|---|---|
| Licence | AGPL-3.0, source code on GitHub (`semprerudi/maschera`) |
| Form of operation here | Docker image `ghcr.io/semprerudi/maschera`, on your own infrastructure |
| Languages | German, French, Italian, English |
| Detection | a language model (inside the image) and fixed patterns with check digits, both inside the service |
| Compute | CPU, x86-64; no graphics card needed |

## Data flows

```
Browser ──HTTPS──> organisation's login proxy ──HTTP──> MASCHERA (container)
   │                                                        │
   │ paste the masked text by hand                          └─ no outbound connection
   v
AI service (chosen by IT)
```

- **MASCHERA sends nothing to an AI service.** There is no endpoint for it;
  `/api/senden` answers 404 (`T-API-10`). Pasting is done by hand.
- **No outbound connection**, with one exception: «Check for updates» asks GitHub for
  the latest release on click. IT turns this off with a policy, and the service then
  never asks (`T-API-45`). The model is inside the image; Hugging Face is switched
  offline at every entry point.
- **No telemetry.** No fonts from outside (the service serves IBM Plex itself), no third-party scripts, no tracking pixels. A
  Content Security Policy allows only the service's own address.

## What is stored

| | |
|---|---|
| Documents, masked texts, dictionary | **never.** An uploaded document stays in memory; Office files, PDF and images go through stdin into a separate reader process and never touch the temporary directory (`T-API-43`). The dictionary download is created in the browser |
| Access log | **none.** No `--access-logfile`, the Werkzeug log is off. The container log gets start and error messages, never document content |
| Settings | only on an explicit command of the person: templates, own rules, plain-text preferences, settings. In the volume `/home/maschera/.config/maschera`, one folder per user with mode 0700, files 0600 (`T-API-39`, `T-API-44`) |
| Error events | the last five, in memory only: time, key, type of exception, never its text. Empty under a non-local host name (`T-API-41`) |

Templates and own rules can contain names if a person writes them that way. The
volume therefore belongs in the backup and under the same rules as other work data.

## Access and users

- **MASCHERA has no login of its own.** The organisation's login proxy goes in front
  of it (OIDC, for example Entra ID through oauth2-proxy, Authelia, Authentik).
- **Users come from the proxy.** `MASCHERA_BENUTZER_KOPF` names the header with the
  user name. Without a valid header the service answers every request with 403, with
  no fallback to a shared folder (`T-API-44`).
- **The service trusts the header because it can only be reached through the proxy.**
  Operations must ensure this: the port bound to `127.0.0.1` or not published at all,
  and the proxy overwrites a header sent by the browser. MASCHERA cannot check this on
  its own.
- **Host check:** `MASCHERA_WIRT` names the host the service is reached under; any
  other `Host:` gets 403 (protection against DNS rebinding). Writing requests from
  foreign sites are refused (`T-API-31`).

## IT policies

A folder mounted read only (`/etc/maschera`) sets what no person can change
(`T-API-45`, `T-OBERFLAECHE-101`):

| Policy | Effect |
|---|---|
| `update_suche: false` | the service never asks GitHub |
| `pflicht_tags` | these kinds always stay masked, also for a single document |
| `dienste` | only these AI services can be chosen |
| `hinweis`, `hinweis_link` | one sentence per language and a link, for example to the AI policy |
| `regeln.yaml` | the organisation's own patterns (customer or case numbers), for everyone, cannot be turned off |

A faulty policy stops the start, with the reason in the container log. So a policy
never silently fails to apply.

### Deployment to Windows computers

The signed installer can be rolled out through Intune, SCCM or a group policy, without a window, for
all accounts of a computer (since 3.1.0, elevated session):

```powershell
MASCHERA-latest-x64-setup.exe /ALLUSERS /VERYSILENT /NORESTART
```

The Windows version reads the same policies from `C:\ProgramData\MASCHERA`. Without `/ALLUSERS`,
MASCHERA installs only for the signed-in person, without administrator rights.

## Container

| | |
|---|---|
| Base | `python:3.13-slim`, pinned by digest; Debian security updates installed at every build |
| User | `maschera` (UID 10001), not root |
| Template `compose.yaml` | read-only file system, `/tmp` as tmpfs with `noexec`, `nosuid`, `nodev`; all capabilities dropped; `no-new-privileges`; memory limited to 6 GB (`T-VERPACKUNG-43`) |
| Port | 4141 inside the container; the template publishes it on `127.0.0.1` only |
| Health check | `GET /api/zustand` every 30 seconds |
| Size | about 3.1 GB, model included |
| Concurrency | one document at a time; further requests wait |

## Supply chain

- **Signed image:** cosign without a key of its own, bound to the release workflow on
  GitHub; plus a signed build provenance attestation (SLSA). The commands to verify
  are in [SERVER_SETUP.md](SERVER_SETUP.md).
- **SBOM** (SPDX) for the image with every release.
- **Vulnerability scan:** trivy scans the image in the release workflow and stops on a
  fixable finding rated high or critical.
- **Dependencies** pinned with hashes (`--require-hashes`), no extra package index
  except PyTorch's for the CPU build, used only while building (ONNX export); the
  packages run without PyTorch.
- **Model** at a fixed revision, checksum per file, `safetensors` only, https only (`T-MODELL-12`, `T-MODELL-15`, `T-MODELL-16`).
- **Input:** Office files (Word, Excel, PowerPoint, OpenDocument), PDF and images are
  read and written in separate processes with time and memory
  limits, mail (`.eml`, `.msg`, `.mbox`) in the service itself, within the upload size
  limit; DTDs, ZIP bombs and deep nesting are refused. The readers are fuzzed
  (`T-VARIANTEN-6`).

## How good the detection is

Measured with the bundled model; figures and method in the [README](../README.md). On
2000 generated texts 0.01 % of the characters of personal data stayed readable; on
nine real documents none of 280 details was missed, on 40 Wikipedia biographies 0.8 %
of the details stayed partly readable. The organisation's own documents may differ. Checking the
text before passing it on therefore remains mandatory.

## Reporting vulnerabilities, support

- Report privately through GitHub (tab **Security**, **Report a vulnerability**); first
  answer within 7 days. Details: [SECURITY.md](../SECURITY.md).
- The latest series is supported; older series get no fixes.
- No maintenance contract, no guaranteed availability. If you need either, talk to the
  developer first.

## What is not promised

- Complete detection. A value that is missed goes out with the text.
- Protection against an attacker with access to the server or the volume.
- An assessment under the Swiss FADP or the GDPR for the specific use. That belongs to
  the organisation's data protection office before productive use.
