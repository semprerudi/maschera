<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/logo-dunkel.png">
  <img src="docs/bilder/logo-hell.png" alt="MASCHERA" height="80">
</picture>

### Free PII masking for Swiss documents, on your own device.

**English** · [Deutsch](README.de.md) · [Français](https://www.maschera.ch/fr/) · [Italiano](https://www.maschera.ch/it/)

<p>
<img src="https://img.shields.io/badge/tags-47-1f5f3d" alt="47 tags">
<img src="https://img.shields.io/badge/languages-DE%20FR%20IT%20EN-1f5f3d" alt="German, French, Italian, English">
<img src="https://img.shields.io/badge/runs%20on-CPU-1f5f3d" alt="Runs on the CPU">
<img src="https://img.shields.io/badge/offline-no%20account-1f5f3d" alt="Offline, no account">
<img src="https://img.shields.io/github/v/release/semprerudi/maschera?label=release&amp;color=555" alt="Latest release">
<a href="LIZENZ.md"><img src="https://img.shields.io/badge/licence-MIT%20%2F%20AGPL--3.0-555" alt="Licence"></a>
<a href="https://scorecard.dev/viewer/?uri=github.com/semprerudi/maschera"><img src="https://api.scorecard.dev/projects/github.com/semprerudi/maschera/badge" alt="OpenSSF Scorecard"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/vorschau-en-dunkel.png">
  <img src="docs/bilder/vorschau-en-hell.png" alt="MASCHERA in three columns and in one column, with an invented example masked">
</picture>

**[www.maschera.ch](https://www.maschera.ch/en/)**

<p>
<a href="https://www.maschera.ch/en/#herunterladen"><img src="https://img.shields.io/badge/Download-Windows-1f5f3d?style=for-the-badge" alt="Download for Windows"></a>
<a href="https://www.maschera.ch/en/#herunterladen"><img src="https://img.shields.io/badge/Download-macOS-1f5f3d?style=for-the-badge" alt="Download for macOS"></a>
<a href="https://www.maschera.ch/en/#herunterladen"><img src="https://img.shields.io/badge/Download-Linux-1f5f3d?style=for-the-badge" alt="Download for Linux"></a>
<a href="https://www.maschera.ch/en/#herunterladen"><img src="https://img.shields.io/badge/Download-Docker-1f5f3d?style=for-the-badge" alt="Download for Docker"></a>
</p>

</div>

**Free, open-source PII masking for Swiss documents: on your own
device, on the CPU, with no GPU and no network while it runs.** Four
languages: German, French, Italian, English.

You have a letter, an email thread or a PDF and want to ask an AI tool
about it, but the names, social security numbers and addresses should
stay behind. MASCHERA replaces them with placeholders:

    Sehr geehrte Frau Brülhart       ->   Sehr geehrte Frau [FULLNAME_1]
    AHV 756.1234.5678.97             ->   AHV [AHVN13_1]
    Lindenstrasse 12, 3011 Bern      ->   [STREET_1] [BUILDINGNUM_1], [ZIPCODE_1] [CITY_1]

You give the masked text to the service of your choice. Paste the answer
back, and MASCHERA puts the real values in again.

**Or a whole file, masked in its own format (since 3.0.0).** Drop a Word,
PDF, PowerPoint, Excel or OpenDocument file, or an image, and MASCHERA
gives it back masked: Word and the office formats keep their formatting,
PDF and images get black bars, and text in scans and images is recognised
and blacked out as well. Before the file comes back, MASCHERA reads it once
more; if a value is still in it, you still get the file, with a warning
saying where. MASCHERA accepts no liability: check the file yourself and
finish the redaction if needed.

If the AI service edits such a file, MASCHERA also takes the edited Word,
PowerPoint, Excel, OpenDocument or text file back and puts the real values
in again (since 3.5.1).

<p align="center">
  <img src="docs/bilder/demo-en.gif" width="840" alt="An invented letter in Word is masked, opened as Word with placeholders and pasted into an AI service, and the answer comes back with the real values restored">
  <br><sub>Sharper, in four languages and in dark mode: <a href="https://www.maschera.ch/en/#ablauf">www.maschera.ch</a></sub>
</p>

Made for everyone who works with Swiss documents: federal, cantonal and
municipal administrations, companies, law firms, associations and private
individuals. Useful wherever the Swiss Federal Act on Data Protection
(FADP/revDSG) or the GDPR applies: what MASCHERA finds stays out of the
text you share. It does not replace your own check (see the measurements
below).

**Detection runs entirely on your device.** While it runs, nothing is
downloaded and nothing is sent: no fonts, no icons, no analytics. There
is no endpoint that sends text anywhere, and there never will be; the way
out always goes through your clipboard.

⚠️ **The model is 0.9 GB, and there are two ways to ship it.** The
AppImage, the Windows installer, both Mac packages and the Docker image
carry it: download, start, done. The Flatpak fetches it **once, on first start**: from a
named source, with a checksum, and only after you agree. If you are not
on Wi-Fi right now, decline and fetch it later. **After that, both are
equally offline.**

*maschera* is Italian for **mask** and carries the Swiss country code
**CH** in the middle.

- Model: [semprerudi/maschera-ch-v83](https://huggingface.co/semprerudi/maschera-ch-v83)
- Report a bug: [new issue](https://github.com/semprerudi/maschera/issues/new?template=fehler.yml) (in the app: menu, «Report an issue», copies the system info first); security issues [privately](https://github.com/semprerudi/maschera/security/advisories/new)

> ⚠️ **Pseudonymisation, not anonymisation.** As long as the dictionary
> exists, the process can be reversed, and under Swiss data protection
> law (revDSG) the data remain personal data. That is why the button says
> "Mask".

Built on [rizzo-pii](https://github.com/Rizzo-AI-Academy/rizzo-pii) by
Simone Rizzo (MIT). Not affiliated with the original project; no rights
to the "Rizzo AI Academy" name are claimed.

<p align="center">
  <img src="docs/bilder/ablauf-en.svg" width="860" alt="Animated sketch: personal details become placeholders on the device, only these go to the AI service, and the vocabulary turns the answer back into the final text">
  <br><sub><a href="https://www.maschera.ch/en/how-maschera-works/">See every step in detail</a></sub>
</p>

### What MASCHERA can do

- **Secure:** Runs entirely on your device · No account, no subscription, no network · Never sends text · Stores no document and no log · Save the vocabulary encrypted with a password · Free software, open measurements
- **Powerful:** 47 types of personal data · German, French, Italian, English · AHV, IBAN and UID with check digit · Numbers even with a typing error · Even spaced lettering such as “S m i t h”
- **All common files:** Word, Excel, PowerPoint, OpenDocument · PDF, even with a password · E-mails from Outlook and Thunderbird · HTML, CSV, JSON, RTF and more · Office and text back in the same format
- **Several files:** Up to 30 files at once · Word, Excel, PDF and images mixed · The same person, the same placeholder everywhere · All masked, back in one ZIP · Turn edited files back together
- **Scans and photos:** Skewed, sideways or upside down · Faint print or photographed in shadow · Tables with ruled lines · Forms with one box per letter · Images in Word, Excel, PowerPoint and PDF
- **Practical:** Drag a file in, get it back masked · With placeholders or redacted · Correct with a right-click · Comments, footers and links too · Waits next to the clock, ready at once
- **Continue with AI:** ChatGPT, Claude, Copilot, Gemini, Mistral · Your own prompt templates · Turn the AI answer back · Whole files edited by the AI as well · Changed placeholders are reported
- **For organisations:** Windows, macOS, Linux and Docker · As a service in your own network · IT defaults for everyone · Your own rules for your numbers · API and MCP

### Which files work, there and back

| Files | Back masked | Back with the real details |
|---|---|---|
| Word, Excel, PowerPoint, OpenDocument, templates too | in the same format | yes |
| Text, HTML, CSV, JSON, XML, Markdown, YAML, subtitles and other text files | in the same format | yes |
| Mail (EML, MSG, MBOX), RTF, calendars (ICS), contacts (VCF) | as text (.txt) | yes, as text |
| PDF, scanned ones too | as a redacted PDF | no |
| Images: JPG, PNG, TIFF, GIF, BMP, WebP, AVIF, HEIC | as a redacted image, multi-page TIFF as a PDF | no |

**Several files at once (since 3.5.1)**

- Drop up to 30 files together, different types too, and mask once. The same
  person gets the same placeholder in every file.
- The button “5 files with tags” (on a phone “ZIP with tags”) then downloads
  all of them masked in one ZIP, each in its own format.
- If the AI edited them, unpack the ZIP and choose them all together with
  “File” below the answer. You get a ZIP with the real details.
- If a file cannot be masked, MASCHERA names it and says why. The others still
  arrive.
- In the prompt all files become one text. If you change the original text by
  hand, only the text remains and there is no ZIP.

**What does not work**

- The old formats .doc, .xls and .ppt: save them as .docx, .xlsx or .pptx
  first.
- Office files with a password. For a PDF with a password, MASCHERA asks for
  it.
- ZIP files: unpack them first.
- HEIC photos in browsers that do not know the format: save them as JPG.

## How good is it?

The shipped model (`runs/ch-v83`) was tested in two ways. **Both results
are here, including the less flattering one.**

| | practice texts (synthetic) | real documents (gold documents) |
|---|---|---|
| Size | 2000 generated texts, 31,168 personal details (gold spans) | 9 real documents, 280 personal details (gold spans) |
| **Left visible** (leak rate) | **0.01 %** (rounded up): 13 details missed in whole or in part | **0 %**: none of the 280 missed |
| Overall score (micro-F1, 1 = perfect) | 0.936 | 0.769 |
| Masked too much | 1936 places | 113 places |
| Anyone can recheck it | **yes** | **no** |

The **leak rate** is the share of letters and digits belonging to personal
details that can still be read after masking. The **overall score** sums
up how often MASCHERA finds the right places and how often it gets it
wrong.

**The practice texts** are generated by MASCHERA itself, from templates
and lists of names. The lists are built from public Swiss data first
(the measurement stops if they are missing); with the same lists, anyone
with the source code gets exactly the same numbers:

```sh
python3 packs/ch/nomenclatures/build.py --fetch --build
python3 tools/mess_synthetisch.py --model runs/ch-v83 --n 2000
```

The public sources are updated from time to time. A fresh download can
therefore shift the numbers slightly. Each measurement prints a short
fingerprint of the lists it used; compare numbers only between runs with
the same fingerprint.

The numbers in the table were measured this way with MASCHERA 3.5.1. The
texts depend on the templates and the generator: if those change, the
numbers change with them, and the table has to be measured again.

⚠️ **Job titles and family roles are counted, too.** These two kinds of
detail came with 2.5.0, and they are hard on purpose: "Lehrer" or
"Mutter" is often an ordinary word. Until 2.7.0 they caused most leaks,
usually the first word of a job title whose rest was masked as an
organisation. Since 2.7.0 the whole title stays masked, and together with
adjusted thresholds for ages and places the leaks in the practice texts
fell from 343 to 35. Since 3.0.0 a name found once is masked wherever
it appears in the document, and a few rules after the model mask places
and second first names that the model only half finds; with 3.5.1, 13 are left.
Of these, 8 are job titles and one is a family role; all other personal
details together leak 4 times in 27,322, each time an organisation. Since 2.7.0, punctuation next to a
placeholder no longer counts as a leak, only letters and digits. The
figures are not comparable to those of the model before 2.5.0 (0.02 %),
which knew neither kind of detail.

⚠️ **The practice texts are familiar to the model.** They are built from
the same templates as the texts it learned from. It has never seen the
names and numbers in them, though, so it really has to recognise them
and cannot know them by heart. Real letters are still harder. That is why
there is a second test.

**The real documents** are nine letters in which every personal detail was
marked by hand. Because they contain real personal data, they are not
published, so nobody can recheck this number. It is the most honest one,
though. How to build your own test documents: `specs/09_evaluation.md`
(German).

⚠️ **Nine documents are not many.** If two models differ by less than
about 0.06 in the overall score, that is chance with so few documents, not
an improvement. That includes the step from 3.1.0 (0.718) to 3.5.1
(0.769). MASCHERA 2.7.0 left 6 of the 280 visible (1.27 %), since 3.0.0
it is none.

**What this means for you:** none missed in nine documents does not mean
none missed in yours. On the Wikipedia texts in the comparison below,
0.4 % stayed visible. MASCHERA takes the work off
your hands, not the responsibility: **look at the masked text before you
pass it on.** That is why area 02 shows every finding in colour, with
where it came from.

⚠️ **Masking too much is not a leak.** One word too many hidden makes the
text a little harder to read; one word too few gives away a personal
detail. When in doubt, MASCHERA hides too much.

### Compared with other tools

In December 2026 MASCHERA was compared with three freely available tools
on the same texts: [Presidio](https://github.com/microsoft/presidio)
(Microsoft, standard settings), [GLiNER PII](https://huggingface.co/urchade/gliner_multi_pii-v1)
and the [OpenAI Privacy Filter](https://huggingface.co/openai/privacy-filter)
(with OpenAI's own library). All four ran locally on the same computer.

| Personal details left readable in whole or in part | MASCHERA | GLiNER | Presidio | OpenAI |
|---|---|---|---|---|
| 40 Wikipedia biographies of Swiss people, 533 details | **0.4 %** | 11.8 % | 17.1 % | 82.6 % |
| 16 everyday Swiss documents, 201 details | **0 %** | 21.4 % | 30.8 % | 12.9 % |
| Masked too much, Wikipedia (share of masked letters) | 30.7 % | 6.2 % | 4.8 % | 1.2 % |

Counted are names, addresses, places, dates, e-mail, phone, AHV number
and IBAN, in German, French, Italian and English. A detail counts as
readable if any letter or digit of it stays visible.

⚠️ **How to read this.** The other tools are general and mostly trained
on English; the result says "for Swiss documents", not "better in
general". The OpenAI filter leaves public figures visible on purpose: it
treats an encyclopaedia entry as public. In a Swiss file the same names
are private. MASCHERA, in turn, masks far too much in running text,
mostly job titles and family roles ("politician", "son"), which it hides
on purpose. The everyday documents were written for this test by Claude and
appear in none of MASCHERA's templates. The personal details in both sets
were marked by Claude, which also wrote MASCHERA's code, following rules
fixed before marking. The Wikipedia texts themselves come from other
authors. Some rules in MASCHERA 3.0.0 were written after errors found
on the Wikipedia texts (a month after "since" taken for a first name, a
second first name left visible); before them, MASCHERA left 1.5 % readable
there. For the model of 3.5.1, both sets also helped to choose between
several candidates. For MASCHERA, they are therefore no longer independent
tests.

Anyone can recheck the table. Texts, markings and scripts are in
[`tools/vergleich/`](tools/vergleich/), the Wikipedia texts with source
and licence (CC BY-SA 4.0):

```sh
python3 tools/vergleich/saetze.py wiki
python3 tools/vergleich/fremde.py auswerten wiki
```

The other tools run in a separate environment; their versions are listed
in [`tools/vergleich/README.md`](tools/vergleich/README.md).

## The model

`ch-v83`, a fine-tuned **ModernBERT** (`jhu-clsp/mmBERT-base`), 22
layers, 308 M parameters. Trained on **synthetic** data generated from the
templates and nomenclatures in this repository and, since 3.5.1, on
published news from [Wikinews](https://www.wikinews.org/) in which names,
companies, places and dates were replaced by invented ones. It has never
seen a confidential document.

The weights are on Hugging Face under **MIT**:
[semprerudi/maschera-ch-v83](https://huggingface.co/semprerudi/maschera-ch-v83).
They are not part of this repository, because 1.2 GB does not belong in Git.

**The base path is open.** This training data is not shipped as a
file, it is GENERATED. Templates, nomenclatures and generators are in
this repository:

```sh
python3 tools/generate_dataset.py --n 40000 --rauschen 0.08 \
        --zone training --seed 2026 --out dataset.jsonl
python3 tools/generate_dataset.py --n 2000 --rauschen 0.08 \
        --zone halten --seed 63 --out eval.jsonl
python3 train.py --data dataset.jsonl --eval-data eval.jsonl \
        --out runs/eigenes --max-length 512 --seed 4711
```

### What `ch-v83` was trained with

`ch-v83` was not trained from scratch. It continues `ch-v74b` (the model
of 3.1.0), which continues `ch-v71f` (2.5.0 to 3.0.0), which continues
`ch-v63b`, trained with the commands above and seed 4711. In several short
runs it also learned from invented tables, lists, case notes and short
case numbers, from surnames that are ordinary words as well ("Winter",
"Koch"), and from Wikinews texts with replaced names. So that nothing gets
lost, the previous model watched over each run as a teacher
(distillation). Two intermediate stages are weighted means of two models.

⚠️ The generators of these additional examples are not part of the
repository, so `ch-v83` cannot be rebuilt from it; the steps are described
in `specs/08_synthese_training.md` (German). Licence of the Wikinews
texts: CC BY 2.5 (German, French) and CC BY 4.0 (Italian, English).

The last run, read from `training_args.bin` and its log:

| | |
|---|---|
| Start and teacher | `ch-v81` (intermediate stage), weight 4 |
| Data | 105,666 examples, 17,000 of them terse notes |
| Epochs | 1 |
| Learning rate | 1.0e-5, linear, warmup 0.1 |
| Batch | 8 × 2 (gradient accumulation) |
| Weight decay | 0.01 |
| Precision | bf16 |
| max_length | 512 |
| **Training seed** | **4711** |

⚠️ **`train.py` defaults to seed 2026**; the shipped run used **4711**.
Without `--seed` you get a different model.

⚠️ **The seed of the TRAINING SET is not published.**
`generate_dataset.py` writes it into the header of the `.jsonl`, but that
file is not part of the repository. The command above uses 2026; that is
a recommendation for rebuilding, **not a statement about the shipped
run**. The path can be walked; the exact trail of that one run cannot.

⚠️ **`--zone` is not optional.** Without it, training and evaluation sets
draw from the same nomenclature, and the numbers would fit "recognises
names" and "memorised the list" equally well.

⚠️ **And the same seed is not enough.** If the generator changes, the
same command produces a different data set; the code version is part of
the recipe.

⚠️ **`--ohne-modell` (without model) is not an operating mode.** Without
the model only checksums and patterns apply, and every name gets
through. The command line allows it for measurements and says so.

## Install

Three ways on Linux, an installer for Windows, and two disk images for macOS. They differ in exactly one
question: **does the model ship with the package, or is it fetched on
first start?**

| | Package | Model | For whom |
|---|---|---|---|
| **AppImage** | about 1.1 GB | included | one executable file; no installation, no dependencies |
| **Flatpak** | about 0.2 GB, plus the KDE runtime from Flathub | fetched, 0.9 GB | Debian, Ubuntu, Fedora, openSUSE, Arch, wherever Flatpak runs |
| **Windows installer** | about 0.9 GB | included | Windows 11, 64-bit; installs without administrator rights |
| **macOS disk image, Apple silicon** | about 0.9 GB | included | Macs with Apple silicon, macOS 14 Sonoma or newer; not signed |
| **macOS disk image, Intel** | about 0.8 GB | included | Intel Macs, macOS 13.4 Ventura or newer; not signed |
| **Docker** | about 2.3 GB | included | running as a service; interface in the browser |

If the model is fetched, **the first start asks first**: it names source,
size and destination, and "Later" closes the application without
downloading anything. After that everything runs offline. The one exception
is yours to choose: "Check for updates" in the menu asks GitHub once for the
newest version number, nothing else, and never without that click.

AppImage and Flatpak bring their own libraries and do not depend on what
else is installed on the system.

### Download

The ready-made files are on the
[releases page](https://github.com/semprerudi/maschera/releases/latest).

```sh
chmod +x MASCHERA-latest-x86_64.AppImage
./MASCHERA-latest-x86_64.AppImage
```

```sh
flatpak install --user MASCHERA-latest-x86_64.flatpak
flatpak run ch.maschera.Maschera
```

The Flatpak fetches the KDE runtime from Flathub when installed.

On Windows, run `MASCHERA-latest-x64-setup.exe`. Since 3.1.0 the installer
and the program are signed with a Certum certificate.

On macOS, open `MASCHERA-latest-arm64.dmg` (Apple silicon) or
`MASCHERA-latest-x86_64.dmg` (Intel) and drag `MASCHERA` into *Applications*.
Which one you need: Apple menu → *About This Mac*, "Chip" means Apple silicon,
"Processor" means Intel. Intel Macs on Ventura 13.0 to 13.3 update through
*Software Update* first. The app is not signed, and recent macOS
versions do not let you open it with a right click. Remove the quarantine flag
once, in *Terminal*:

```sh
xattr -dr com.apple.quarantine /Applications/MASCHERA.app
```

Since 3.0.0 the packages compute the model with onnxruntime instead of
PyTorch: Windows, both Macs, the AppImage, Docker, the Flatpak and the Arch
package.
On the gold test set and on 2000 synthetic cases they mask exactly the same;
they are smaller and need less memory.

**Announcement: the Intel Mac package will end.** GitHub provides Intel Mac build
machines until about August 2027, and the Intel build already carries an older
PDF library with two open vulnerabilities (below). The last release built before
then will be the last one for Intel Macs. It stays available for download, but
gets no further fixes. After that, Intel Macs can keep using MASCHERA through
the Docker image, which is updated with every release.

For PDF the Intel build carries an older PyMuPDF (1.28.2), because the current one
is not available for Intel Macs. Two known vulnerabilities are not fixed in it
(CVE-2026-111497, CVE-2026-112036). MASCHERA rejects PDFs with the affected filter
beforehand and reads every PDF in a separate process with a time limit. Three more
vulnerabilities of this version are not reachable from MASCHERA (they concern writing
annotations and the command line tool); the reasoning is in
`tools/paket/requirements-pdf-macos-intel.txt`. On an Intel Mac, still only open PDFs
whose origin you know. **For PDFs of unknown origin on an Intel Mac, use the Docker
image instead:** it carries the current PyMuPDF 2.3 without these vulnerabilities.

The Apple silicon build has been tested on one Mac so far, including
"Copy and open …"; the Intel build so far only in GitHub's build. Messages from Apple Mail cannot be dragged straight into
the window (Mail hands over no file); drag them to the desktop first, then in.

### Docker

A ready-made image, about 2.3 GB, the model included:

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.1
```

Then open `http://127.0.0.1:4141` in the browser. The server keeps
nothing: no document, no dictionary, no log. To keep your own rules and
settings across restarts, add `-v maschera-config:/home/maschera/.config/maschera`.
Behind a reverse proxy or under another name than `127.0.0.1`, set
`MASCHERA_WIRT`; see `tools/paket/LIESMICH.md` (German). For several users
behind a sign-in proxy (in a company, say), `MASCHERA_BENUTZER_KOPF` names the
header that carries the user name; each person then has their own templates,
rules and preferences (since 2.9.0). For running it in an organisation, with
login, policies set by IT and acceptance checks, see
[`docs/SERVER_SETUP.md`](docs/SERVER_SETUP.md); for the IT security staff,
[`docs/DATASHEET.md`](docs/DATASHEET.md). Both also exist in French
([server guide](docs/GUIDE_SERVEUR.md), [datasheet](docs/FICHE_TECHNIQUE.md)) and Italian
([server guide](docs/GUIDA_SERVER.md), [datasheet](docs/SCHEDA_TECNICA.md)).

### Verify the downloads

Every release carries `SHA256SUMS`. Put it next to the files you downloaded
and check them:

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

On macOS, `shasum -a 256 MASCHERA-latest-arm64.dmg` (or `…-x86_64.dmg`) prints the sum to compare
with the matching line in `SHA256SUMS`.

From 2.7.0 on, `SHA256SUMS` itself is signed by the release workflow (keyless, with
cosign). Checking the signature checks every package listed in it:

```sh
cosign verify-blob --bundle SHA256SUMS.sigstore.json \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/vX.Y.Z \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com \
    SHA256SUMS
```

From 2.9.0 on, every file of a release also carries a build provenance
attestation (SLSA): which workflow built it from which commit. With the GitHub
CLI:

```sh
gh attestation verify MASCHERA-latest-x64-setup.exe --repo semprerudi/maschera
```

The Docker image is signed (keyless, with [cosign](https://github.com/sigstore/cosign))
from 1.0.2 on; 1.0.1 is not. Which command applies depends on the image's
version; put it in place of `X.Y.Z` (`:latest` is always the newest release, see
the last command). The first images were signed by hand, tied to the GitHub
account's `noreply` address, the same one that appears on the commits:

```sh
cosign verify ghcr.io/semprerudi/maschera:X.Y.Z \
    --certificate-identity 30689933+semprerudi@users.noreply.github.com \
    --certificate-oidc-issuer https://github.com/login/oauth
```

Later images up to 2.1.0 were signed by a separate repository workflow
(`abbild-signieren.yml`, removed in 2.9.0; its signatures stay valid). Verify those
with that workflow's identity:

```sh
cosign verify ghcr.io/semprerudi/maschera:X.Y.Z \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/abbild-signieren.yml@refs/heads/main \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

From 2.1.1 on, the release workflow (`.github/workflows/release.yml`) builds and
signs the image when a version is tagged, `:latest` included. Verify those with
the tag in the identity:

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.1 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.1 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

From 2.8.0 on, the image also carries a signed provenance statement (SLSA):
which workflow built it from which commit. Check it with:

```sh
cosign verify-attestation --type slsaprovenance1 ghcr.io/semprerudi/maschera:3.5.1 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.1 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Each release carries an SBOM (SPDX) for the Docker image and the AppImage
(since 1.0.1), for the Windows installer and both Mac packages (since
2.7.0), and for the Flatpak (since 3.0.0).

### Build it yourself

```sh
fish tools/paket/appimage_bauen.fish          # AppImage
flatpak-builder --user --install \
    --state-dir bau/zustand bau/ziel \
    tools/paket/ch.maschera.Maschera.yml      # Flatpak
fish tools/paket/bauen.fish                   # Docker
```

```powershell
.\.venv\Scripts\python.exe tools\paket\windows_bauen.py   # Windows, on Windows
```

`tools/paket/LIESMICH.md` (German) describes each path and the decisions
behind it, including how to fetch the model for the AppImage and Docker
builds. `tools/paket/WINDOWS.md` (German) describes the Windows build as it was run;
`tools/paket/MACOS.md` describes the macOS build, which runs on GitHub (workflow `Pakete bauen`, started by hand).

## For other programs: API and MCP

Since 3.0.0, other programs can use MASCHERA for masking, such as an AI gateway, your
own script or an AI tool like Claude Desktop.

**Turn it on.** In the desktop app the API is off. Under Settings, "API for other
programs", turn it on and copy the key. It is shown only once. On a server (Docker),
the login proxy controls access.

**API.** `POST /v1/mask`, `/v1/analyze`, `/v1/unmask`, `GET /v1/status`. The OpenAPI
description is at `GET /v1/openapi.json`.

```sh
curl -s http://127.0.0.1:4141/v1/mask \
  -H "Authorization: Bearer msk_…" \
  -H "Content-Type: application/json" \
  -d '{"text": "Tel. 079 123 45 67"}'
```

**MCP.** For AI tools, `MASCHERA --mcp` starts an MCP server that passes requests on
to the running MASCHERA. Entry for Claude Desktop (`claude_desktop_config.json`):

```json
{ "mcpServers": { "maschera": {
    "command": "/path/to/MASCHERA-latest-x86_64.AppImage",
    "args": ["--mcp"],
    "env": { "MASCHERA_SCHLUESSEL": "msk_…" } } } }
```

The AI model gets **only masked text**. The mapping stays on your device;
`unmask_to_file` writes the restored answer to a new file and only tells the model that
it was written. Recommended: also set
`"MASCHERA_MCP_ORDNER": "/path/to/documents"` in `env`, so the connector reads and writes only
there; without it, every folder that is not hidden is allowed. Tested on Linux (AppImage and source: `python -m app.mcp_bruecke`);
Windows and Mac will follow. Details in [`specs/07_api.md`](specs/07_api.md) (German).

## Get started

```sh
python3 tools/run_tests.py
```

54 checks. They need the packages from `requirements.txt` and
`requirements-dev.txt`, but no model, no GPU and no other downloads:
**37 pass straight away in a fresh clone.**

Two need the model and say so; three more skip points as long as the
nomenclature has not been built
(`python3 packs/ch/nomenclatures/build.py`); the window check needs
pywebview, the three browser checks Chromium (`python -m playwright install
chromium`), and the JavaScript check fetches ESLint through `npx` on its
first run. All of them show up in the output:
**a skipped check has checked nothing**, and the runner does not count it
as passed.

```sh
python3 tools/generate_dataset.py --n 20 --show
```

Generates training examples from the templates and shows what the result
looks like.

## Documentation

The code, its comments and the documentation are in German; the
interface speaks all four languages.

[`specs/`](specs/README.md) is the full requirements catalog: goals,
requirements, architecture, flows, the contract of the endpoints, training,
interface, security and every decision with its reason, plus a test catalog
generated from the code.

## Layout

```
packs/ch/          everything Swiss-specific
  taxonomy.yaml      47 tags, frozen BIO order  <- source of truth
  patterns.yaml      regexes with context anchors in four languages
  macros.yaml        coupled slot groups (@address, @person)
  pack.yaml          manifest, label contract hash, backbone
  adapter.py         the pack's interface
  validators/        checksums (AHV, UID, QR, Luhn, GLN)
  generators/        valid identifiers; injector.py: template +
                     nomenclature -> training example
  nomenclatures/     build.py + data sources (data NOT in the repo)
  templates/         templates per language

core/              language-independent mechanics
  recognizers.py     regex + anchors + checksums
  masking.py         masking, dictionary, propagation
  pruefsummen.py     checksums valid in every country (IBAN)
  alignment.py       character span <-> BIO (tokenizer-independent)
  evaluate.py        leak rate, per-entity metrics
  inference.py       the three stages combined

app/               interface and service
tools/             tools
  run_tests.py         all checks
  check_taxonomy.py    label contract
  generate_dataset.py  generate a training set
  verify_tokenizer.py  check tokenizer assumptions (needs transformers)
  mess_synthetisch.py  the reproducible measurement
  build_release.py     ONNX + INT8 (optional, not the shipping path)
  paket/               AppImage, Flatpak, Docker


train.py           training (needs torch + GPU)
tests/             53 test files
specs/             full requirements catalog (German)
```

## The one rule

The order in `taxonomy.yaml` is a contract. Append new tags, never
insert, never reorder. Otherwise old checkpoints silently map to the
wrong labels.

## Data sources

The nomenclatures come from open government data. All of them require
attribution; it belongs in the model card and in the app, not only
here.

- Surnames, given names: Swiss Federal Statistical Office (BFS)
- Localities with postcodes, streets: Federal Office of Topography
  (swisstopo)
- Places of origin: Federal Office of Justice (BJ/EJPD), eCH-0135
- Company names: Zefix, Federal Commercial Registry Office (EHRA), via
  LINDAS. Terms of use: Provide-the-Source (free use, attribution
  required)
- Job titles: Swiss Federal Statistical Office (BFS), CH-ISCO-19 with the
  occupation index v1.2.4; for English also ESCO. This service uses the
  ESCO classification of the European Commission. Both adapted (filtered
  and extended).
- Family roles: built in the repository from word parts, no outside source

## Licence

**Source code MIT, shipped packages AGPL-3.0.** Which applies when, and
why there are two, is explained in `LIZENZ.md` (German). In short: the
AppImage, the Flatpak and the Docker image carry PyQt6 (GPL-3) and
PyMuPDF (AGPL-3), the Windows installer PyMuPDF; a single MIT over
everything would have promised something the bundled parts do not allow.

The model weights are MIT.

## How it was written

The source code was written with Claude Code (Anthropic), under the
direction and responsibility of the maintainer. From 1.0.1 on, the
commits carry a `Co-Authored-By: Claude` line.
