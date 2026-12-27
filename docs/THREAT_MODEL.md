# MASCHERA threat model

MASCHERA pseudonymises personal data in Swiss documents on the user's own
machine, before the text is pasted into an AI service by hand. This document is
the English summary of the security chapter of the specification,
[`specs/13_sicherheit.md`](../specs/13_sicherheit.md) (German). Where the two
differ, the German chapter and the code are authoritative; a check (T-SPECS-14)
keeps every test named there in this summary too. The test IDs in
brackets (`T-…`) name the checks that hold each property; they are listed in
[`specs/erzeugt/testkatalog.md`](../specs/erzeugt/testkatalog.md).

To report a vulnerability, see [`SECURITY.md`](../SECURITY.md).

## What is protected

- **The plain text of the documents** and the dictionary that maps placeholders
  back to real values. Neither may leave the machine through MASCHERA.
- **The user's settings** (rules, templates, preferences), which can contain names.
- **The integrity of what is shipped**: packages, Docker image and model weights.

## Operating principles

| | |
|---|---|
| **Listens on `127.0.0.1` only** | `--host 0.0.0.0` is possible and prints a warning |
| **Keeps nothing on the server side** | otherwise the service would become a plain text database |
| **Loads nothing from outside** | no fonts from outside (IBM Plex is served by the service itself), no remote libraries. Named exceptions: the port check, the model in the Flatpak after consent, and «Check for updates», only on click and through the local service |
| **Sends nothing** | there is no `/api/senden`; pasting into an AI service is done by hand (T-API-10) |
| **Behind a reverse proxy** | only with authentication in front of it; `MASCHERA_WIRT` names the host |

## What is written to disk

Nothing except the user's settings, all under `~/.config/maschera/`, all only on
an explicit command:

| Endpoint | File |
|---|---|
| `PUT /api/regeln` | `regeln.yaml` |
| `PUT /api/vorlieben` | `klartext.json` |
| `PUT /api/vorlagen` | `vorlagen.json` |
| `PUT /api/einstellungen` | `einstellungen.json` |

The folder gets mode 0700, each file 0600 (T-API-39). In the container the file
system is read only, `/tmp` is a tmpfs with `noexec`, `nosuid` and `nodev`,
without capabilities (T-VERPACKUNG-43).

No document content, no dictionary, no log. An uploaded file stays in memory:
PDF, Word, Excel, PowerPoint and OpenDocument files go through stdin into a
separate reader process and never
touch the temporary directory (T-API-43). Since 3.1.0 the command for that
process accepts only the fixed reader kinds and no path that looks like an option
(T-SCAN-PDF-14). The dictionary download is created in
the browser (`Blob`); the service never sees it. A model fetched on first start
is stored under `~/.local/share/maschera/modelle/`.

## Threats and measures

| Threat | Measure |
|---|---|
| Plain text leaves the device through MASCHERA | No sending path in the code; `/api/senden` answers 404 (T-API-10) |
| Injected code sends text elsewhere | No `innerHTML` with server data, no `eval`, no inline scripts, a Content Security Policy on every response |
| A foreign website talks to the local service (DNS rebinding) | Host check on **all** endpoints. `MASCHERA_WIRT` adds names; `*` turns the check off with a loud warning |
| A foreign website in the same browser submits a form (CSRF) | `POST` and `PUT` only with `Sec-Fetch-Site: same-origin` or `none`, otherwise with a matching `Origin`; else 403 (T-API-31) |
| Another program on the same machine talks to the window's service | A session key per start, as an `HttpOnly`, `SameSite=Strict` cookie; without it 403 on every `/api/` endpoint. «Open in browser» passes a one-time token (one minute, one use), never the key, because the address becomes a process argument (T-API-40). Limits: a program of the same user can read the window's memory; a cookie knows no port; server and browser mode have no key |
| A program uses `/v1` without the user knowing, or an AI model sees clear text through MCP | `/v1` is off in the window until the user turns it on; then only with its own key, stored as sha256, replaceable and revocable; the window's session key does not open `/v1` (since 3.0.0, T-SCHNITTSTELLE-3). The MCP bridge gives the model only masked text and note keys, never the mapping or values; restoring writes to a new file (T-SCHNITTSTELLE-4). Limit: whoever holds the key can mask and gets the mapping, which is the purpose; a program of the same user can read it from the AI tool's configuration |
| The saved vocabulary file falls into the wrong hands | Since 3.5.1 it can be encrypted with a password (AES-256-GCM, key from PBKDF2-SHA256 with 600,000 rounds, T-BEDIENUNG-3); a changed file is rejected. Limits: optional, and a weak password can be guessed |
| The service is reachable on the network | Default `127.0.0.1`; `0.0.0.0` warns; on a network only with authentication in front |
| Users of a server see or change each other's settings | Since 2.9.0, with `MASCHERA_BENUTZER_KOPF` each user has their own folder (0700). Without a valid header every request gets 403, with no fallback to the shared folder; no user name leads out of its folder; a fixed rules path aborts the start. `T-API-44` |
| Forged user header | The service trusts the header only because it can be reached solely through the proxy: port bound to `127.0.0.1`, and the proxy sets the header itself and overwrites one sent by the client (`tools/paket/LIESMICH.md`). MASCHERA cannot check this on its own |
| Path traversal on upload | The file name never becomes a path, including Windows device names |
| Error messages leak server data or text | Responses never contain the text of an exception; reader messages name the file, never the path. Since 3.0.0 the console does not get it either (in server mode Docker keeps the console on disk): only key and type of the exception, also for an error no endpoint catches, and from the reader process only the exception's name (T-API-47) |
| Wrong types disable endpoints | A JSON body must be an object, fields are type checked; answer 400 with a key, never 500. Every writing endpoint is fed wrong bodies (T-API-32) |
| Crafted Word XML (DTD, entities, ZIP bomb, nesting) | Read in a separate process with a time limit (and a memory limit on Linux and in Docker). A DTD is rejected, also in UTF-16. At most 64 MB are unpacked, piece by piece, because the size in the ZIP header can be forged. More than 200 nesting levels are rejected |
| Crafted Excel, PowerPoint or OpenDocument file (since 3.0.0) | The same protection as for Word, in one place (`core/dokumente/paket.py`): separate reader process, no DTD (also UTF-16), at most 200 levels, duplicate part names rejected, 64 MB of XML per part **and** across all parts (images and other parts counted separately since 3.1.0, 200 MB, T-API-67), so that a hundred sheets cannot get around the limit. Empty repetitions in `.ods` are never expanded. Check T-DOKUMENTE-BUERO-7 |
| A reader overlooks a scan | Scans are read by text recognition (since 3.0.0). If nothing can be read, that is an error with a reason, not an empty result |
| Especially sensitive data stays plain text by accident | Tags marked `bspd` require `auch_bspd` |
| Forged model | Fixed commit, checksum per file on download and at every start, including the weights; `safetensors` only. A downloaded ONNX model (Flatpak, Arch) must match the manifest shipped with the program, and its small files are checked before loading (T-MODELL-18). Downloads only over https (T-MODELL-16) |
| Forged package | `SHA256SUMS` signed with cosign, SBOMs, a signed Docker image. Lock files with hashes for every Python package. From 2.9.0 every release file carries a build provenance attestation, verified in the release workflow |
| Outdated system libraries in the Docker image | Every build installs Debian security updates; trivy scans the image in the release workflow and stops on a fixable high or critical finding |
| Dependency confusion | No extra package index; torch comes as a single file without dependencies, everything else from PyPI |
| A crafted PDF attacks the Brotli decoder in MuPDF (CVE-2026-111497) | Brotli names are overwritten before opening; hidden filters are rejected; from 2.9.0 every filtered stream is decoded the way MuPDF decodes it and searched, and a stream that cannot be read the same way is rejected (T-VARIANTEN-5). Objects and streams are checked again before text extraction. Reading runs in a separate process with time and memory limits. The readers are fuzzed (`tools/fuzz_leser.py`, T-VARIANTEN-6) |
| Telemetry of a library | PyMuPDF as core only, without the add-ons that bring onnxruntime; onnxruntime in every package since 3.0.0, with telemetry off; Hugging Face is switched offline at every entry point |
| Personal data in the public repository | Real documents live outside the source tree; a check rejects paths, names and internal files before every publication |

## Response headers

| Header | Value |
|---|---|
| `Content-Security-Policy` | `default-src`, `script-src`, `style-src`, `img-src` and `font-src` each `'self'`; `connect-src 'self'` plus loopback; `object-src 'none'`; `base-uri 'none'`; `frame-ancestors 'none'`; `form-action 'self'` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `no-referrer` |

## What is not promised

- Pseudonymisation is not anonymisation. A value the detection misses goes out
  with the text. The user checks the masked text before copying it.
- The macOS app is not signed. Since 3.1.0 the release workflow signs the
  Windows installer with a Certum certificate.
- Before productive use in an organisation, the responsible data protection
  office should assess it.
