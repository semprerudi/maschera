# MASCHERA: scheda tecnica sicurezza informatica

Per la sicurezza informatica e la protezione dei dati di un'organizzazione che
intende gestire MASCHERA come server. Stato: versione 3.1.0. Tedesco:
[DATENBLATT.md](DATENBLATT.md), inglese: [DATASHEET.md](DATASHEET.md), francese:
[FICHE_TECHNIQUE.md](FICHE_TECHNIQUE.md). L'installazione è descritta in
[GUIDA_SERVER.md](GUIDA_SERVER.md).

Ogni affermazione di questa scheda è coperta da un test nel codice o da un
riferimento; gli identificativi tra parentesi (`T-…`) si trovano in
[`specs/erzeugt/testkatalog.md`](../specs/erzeugt/testkatalog.md). Se questa scheda
diverge dal codice o da [`specs/13_sicherheit.md`](../specs/13_sicherheit.md), fanno
fede il codice e il capitolo 13. In caso di divergenza tra le lingue, fa fede la
versione tedesca.

## Che cosa fa MASCHERA

MASCHERA sostituisce i dati personali di un testo (nomi, indirizzi, numeri AVS, IBAN
e altro, 47 tipi) con segnaposto come `[FULLNAME_1]`. La persona copia a mano il
testo mascherato in un servizio di IA, incolla la risposta di ritorno, e MASCHERA
ripristina i valori reali. **Si tratta di pseudonimizzazione, non di
anonimizzazione:** è reversibile tramite il dizionario, e un dato non riconosciuto
esce insieme al testo. La persona controlla il testo mascherato prima di
trasmetterlo.

| | |
|---|---|
| Licenza | AGPL-3.0, codice sorgente su GitHub (`semprerudi/maschera`) |
| Modalità di esercizio qui | immagine Docker `ghcr.io/semprerudi/maschera`, sulla propria infrastruttura |
| Lingue | tedesco, francese, italiano, inglese |
| Riconoscimento | un modello linguistico (nell'immagine) e modelli fissi con cifre di controllo, entrambi nel servizio |
| Calcolo | CPU, x86-64; nessuna scheda grafica necessaria |

## Flussi di dati

```
Browser ──HTTPS──> Proxy di autenticazione ──HTTP──> MASCHERA (container)
   │                                                     │
   │ incollare a mano il testo mascherato                └─ nessuna connessione in uscita
   v
Servizio di IA (stabilito dall'informatica)
```

- **MASCHERA non invia nulla a un servizio di IA.** Non esiste alcun endpoint per
  farlo; `/api/senden` risponde 404 (`T-API-10`). L'inserimento avviene a mano.
- **Nessuna connessione verso l'esterno**, con un'eccezione: «Cercare aggiornamenti»
  chiede a GitHub, su clic, la versione più recente. L'informatica lo disattiva con
  una regola, e il servizio non chiede mai (`T-API-45`). Il modello si trova
  nell'immagine; Hugging Face è messo offline a ogni punto d'ingresso.
- **Nessuna telemetria.** Nessun carattere esterno (il servizio fornisce IBM Plex da
  sé), nessuno script di terzi, nessun pixel di tracciamento. Una Content Security
  Policy consente solo il proprio indirizzo.

## Che cosa viene salvato

| | |
|---|---|
| Documenti, testi mascherati, dizionario | **mai.** Un documento caricato resta in memoria; file Office, PDF e immagini passano dall'input standard a un processo di lettura separato e non toccano la directory temporanea (`T-API-43`). Il dizionario da scaricare nasce nel browser |
| Registro degli accessi | **nessuno.** Senza `--access-logfile`, registro di Werkzeug disattivato. Nel registro del container finiscono i messaggi di avvio e di errore, mai il contenuto di un documento |
| Impostazioni | solo su comando esplicito della persona: modelli, regole proprie, preferenze per il testo in chiaro, impostazioni. Nel volume `/home/maschera/.config/maschera`, una cartella per utente con permessi 0700, file 0600 (`T-API-39`, `T-API-44`) |
| Eventi di errore | gli ultimi cinque, solo in memoria: ora, chiave, tipo di eccezione, mai il suo testo. Vuoto sotto un nome non locale (`T-API-41`) |

I modelli e le regole proprie possono contenere nomi, se una persona li scrive così.
Il volume va quindi incluso nel backup e sottoposto alle stesse regole degli altri
dati di lavoro.

## Accesso e utenti

- **MASCHERA non ha un'autenticazione propria.** Davanti al servizio si colloca il
  proxy di autenticazione dell'organizzazione (OIDC, per esempio Entra ID tramite
  oauth2-proxy, Authelia, Authentik).
- **Gli utenti arrivano dal proxy.** `MASCHERA_BENUTZER_KOPF` indica l'intestazione
  con il nome utente. Senza un'intestazione valida il servizio risponde 403 a tutto,
  senza ripiegare su una cartella comune (`T-API-44`).
- **Il servizio si fida dell'intestazione perché è raggiungibile solo tramite il
  proxy.** L'esercizio deve garantirlo: porta pubblicata solo su `127.0.0.1` o per
  niente, e il proxy sovrascrive un'intestazione inviata dal browser. MASCHERA non può
  verificarlo da sé.
- **Controllo del nome:** `MASCHERA_WIRT` indica il nome con cui il servizio è
  raggiungibile; ogni altro `Host:` riceve 403 (protezione contro il DNS rebinding).
  Le richieste di scrittura da pagine esterne vengono respinte (`T-API-31`).

## Regole dell'informatica

Una cartella montata in sola lettura (`/etc/maschera`) stabilisce ciò che nessuna
persona può modificare (`T-API-45`, `T-OBERFLAECHE-101`):

| Regola | Effetto |
|---|---|
| `update_suche: false` | il servizio non contatta mai GitHub |
| `pflicht_tags` | questi tipi restano sempre mascherati, anche per un singolo documento |
| `dienste` | sono proposti solo questi servizi di IA |
| `hinweis`, `hinweis_link` | una frase per lingua e un collegamento, per esempio alla direttiva sull'IA |
| `regeln.yaml` | modelli propri dell'organizzazione (numeri di cliente, di pratica), per tutti, non disattivabili |

Una regola errata interrompe l'avvio, con il motivo nel registro del container. Così
una regola non viene mai ignorata in silenzio.

### Distribuzione su computer Windows

Il programma di installazione firmato si distribuisce con Intune, SCCM o criteri di gruppo, senza
finestre, per tutti gli account di un computer (dalla 3.1.0, sessione con privilegi elevati):

```powershell
MASCHERA-latest-x64-setup.exe /ALLUSERS /VERYSILENT /NORESTART
```

La versione Windows legge le stesse regole da `C:\ProgramData\MASCHERA`. Senza `/ALLUSERS` MASCHERA
si installa solo per la persona collegata, senza diritti di amministratore.

## Container

| | |
|---|---|
| Base | `python:3.13-slim`, fissata tramite somma di controllo; a ogni build con gli aggiornamenti di sicurezza di Debian |
| Utente | `maschera` (UID 10001), non root |
| Modello `compose.yaml` | file system in sola lettura, `/tmp` come tmpfs con `noexec`, `nosuid`, `nodev`; tutte le capabilities rimosse; `no-new-privileges`; memoria limitata a 6 GB (`T-VERPACKUNG-43`) |
| Porta | 4141 nel container; il modello la pubblica solo su `127.0.0.1` |
| Controllo di salute | `GET /api/zustand` ogni 30 secondi |
| Dimensione | circa 3,1 GB, modello compreso |
| Simultaneità | un documento alla volta; le altre richieste attendono |

## Catena di fornitura

- **Immagine firmata:** cosign senza chiave propria, legato al processo di
  rilascio su GitHub; con un'attestazione di provenienza firmata (SLSA). I comandi di
  verifica si trovano in [GUIDA_SERVER.md](GUIDA_SERVER.md).
- **SBOM** (SPDX) per l'immagine a ogni rilascio.
- **Ricerca di vulnerabilità:** trivy analizza l'immagine nel processo di rilascio e
  si ferma su un risultato correggibile di livello «alto» o «critico».
- **Dipendenze** fissate con somma di controllo (`--require-hashes`), nessun indice
  di pacchetti aggiuntivo oltre a quello di PyTorch per la versione CPU, usato solo durante la costruzione
  (esportazione ONNX); i pacchetti funzionano senza PyTorch.
- **Modello** in versione fissa, somma di controllo per file, solo `safetensors`,
  solo tramite https (`T-MODELL-12`, `T-MODELL-15`, `T-MODELL-16`).
- **Input:** file Office (Word, Excel, PowerPoint, OpenDocument), PDF e immagini
  vengono letti e scritti in processi separati con limiti di tempo e di
  memoria, le e-mail (`.eml`, `.msg`, `.mbox`) nel servizio stesso, con il limite di
  dimensione del caricamento; DTD, bombe ZIP e annidamenti profondi vengono respinti.
  I lettori sono verificati con fuzzing (`T-VARIANTEN-6`).

## Quanto è buono il riconoscimento

Misurato con il modello fornito; cifre e metodo nel [README](../README.md). Su 2000
testi generati è rimasto leggibile lo 0,01 % dei caratteri di dati personali; su nove
documenti reali nessuno dei 280 dati è sfuggito, su 40 biografie di Wikipedia lo 0,8 % dei
dati è rimasto in parte leggibile. I documenti reali dell'organizzazione possono dare risultati
diversi. Per questo il controllo prima della trasmissione resta obbligatorio.

## Segnalare vulnerabilità, supporto

- Segnalazione privata tramite GitHub (scheda **Security**, **Report a
  vulnerability**), prima risposta entro 7 giorni. Dettagli:
  [SECURITY.md](../SECURITY.md).
- È supportata solo la serie più recente; le serie precedenti non ricevono più correzioni.
- Nessun contratto di manutenzione, nessuna disponibilità garantita. Se Le serve,
  si rivolga prima allo sviluppatore.

## Che cosa non è garantito

- Un riconoscimento completo. Un dato non riconosciuto esce insieme al testo.
- La protezione da un aggressore con accesso al server o al volume.
- Una valutazione secondo la nLPD o il RGPD per l'impiego concreto. Spetta, prima
  della messa in esercizio, al servizio di protezione dei dati dell'organizzazione.
