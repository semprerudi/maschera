## Found a problem?

Please open an [issue](https://github.com/semprerudi/maschera/issues): what you did,
what you expected, what happened, and the system (Windows / macOS / Linux, which
package). Never paste a real document or real names into an issue.

## Downloads

| File | For | Size | Model |
|---|---|---|---|
| `MASCHERA-latest-x86_64.AppImage` | Linux, any distribution | 1.4 GB | included |
| `MASCHERA-latest-x86_64.flatpak` | Linux with Flatpak | 0.2 GB + KDE runtime | fetched once on first start (1.2 GB), after you agree |
| `MASCHERA-latest-x64-setup.exe` | Windows 11, 64-bit | 1.3 GB | included |
| `MASCHERA-latest-arm64.dmg` | macOS 14 or newer, Apple silicon | 1.2 GB | included |
| `MASCHERA-latest-x86_64.dmg` | macOS 13.4 or newer, Intel | 1.2 GB | included, as ONNX |
| `ghcr.io/semprerudi/maschera:{FASSUNG}` | Docker, server | 3.1 GB | included |

Checksums are in `SHA256SUMS`, signed with cosign (`SHA256SUMS.sigstore.json`, see the
README); SBOMs (SPDX) for the Docker image, the AppImage, the Flatpak, Windows and both macOS packages
are attached. The Windows installer and the program are signed with a Certum
certificate. The macOS app is not signed yet: after dragging it
into *Applications*, run once in *Terminal*:
`xattr -dr com.apple.quarantine /Applications/MASCHERA.app`.

The Intel Mac package carries an older PDF library (PyMuPDF 1.28.2) with two known
vulnerabilities. On an Intel Mac, mask PDFs of unknown origin through the Docker image.

```fish
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:{FASSUNG}
```

## Licence

Source code MIT. The shipped packages are AGPL-3.0 because they bundle
PyMuPDF (AGPL-3) and, on Linux, PyQt6 (GPL-3); see `LIZENZ.md`. Model weights:
MIT, [semprerudi/maschera-ch-v74b](https://huggingface.co/semprerudi/maschera-ch-v74b).
