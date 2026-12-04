# MASCHERA 2.7.0

**Molte meno fughe, e tutto quello che ci avete segnalato.** Su 2000 testi di esercizio, 35 dati personali restano leggibili in tutto o in parte, contro 398 con 2.5.1. Due verifiche complete da parte di secondi modelli di IA, **Google Gemini Neon** (in Antigravity) e **Qwen3.8-27B** (in locale, in Unsloth Studio), sono state riprodotte e corrette con **Claude Code (Anthropic, Claude Opus 5.5)**, ogni riscontro con un proprio test. 2.6.0 non è uscita da sola; le sue modifiche sono incluse qui.

## Riconoscimento

- **Le professioni restano mascherate per intero.** Finora la prima parola restava spesso leggibile («Analyste», «Sostituto verificatore») quando il resto veniva letto come organizzazione.
- I **numeri d'incarto** vengono mascherati per intero, non a pezzi («526.4-1441/3/2/1»), anche dietro la loro etichetta sulla riga seguente.
- Un'**età** dopo un nome («Anna Meier (65)») e i **nomi di luogo** composti vengono mascherati in modo più affidabile.
- Un numero AVS con cifra di controllo errata viene mascherato se sulla stessa riga c'è un'etichetta AVS.
- **Un nome dopo un titolo** («Dr. Marco Berset», «Maître Olivier Favre», «l'Avv. Matteo Fontana») vale come nome, anche se il modello lo ritiene un'organizzazione. Finora era mascherato, ma leggibile non appena le organizzazioni dovevano restare in chiaro.
- **Meno mascheramenti inutili:** articoli, formule di saluto, titoli di verbali («Traktanden», «Protokoll», «procès-verbal», «verbale», «agenda») e voci come «Presidenza» restano leggibili. Sigle di ruolo come «PL» sono una professione, le iniziali subito dopo un nome («Petra Arnold, PA») un nome.
- Su 2000 testi di esercizio: tasso di fuga 0,04 % (35 fughe; 2.5.1: 0,15 %, 398). I documenti di riferimento restano a 6 fughe. La punteggiatura accanto a un segnaposto non conta più come fuga.

## Interfaccia

- **Segnala un problema** apre una finestra: cosa serve in una segnalazione, l'avvertenza di non incollare mai dati personali veri, e le informazioni di sistema da copiare in una segnalazione preparata su GitHub.
- Nella finestra dell'app, **Salva e riavvia** funziona di nuovo.
- Le lunghe serie di righe vuote da e-mail e PDF diventano un solo a capo di paragrafo.
- Con la tastiera, una cornice mostra il campo attivo, e Tab resta in una finestra di dialogo aperta.
- Un file danneggiato con modelli o tipi in chiaro viene segnalato invece di sembrare vuoto.
- Senza dizionario, MASCHERA non dice più «anonimizzato definitivamente», e la schermata di benvenuto non promette più che l'IA non vede mai i tuoi dati: ciò che è sfuggito resta nel testo.

## Sicurezza e pacchetti

- Le regole personali si fermano dopo 2 secondi per regola e per testo invece di bloccare il servizio.
- La pagina d'errore della finestra non inserisce più l'errore come HTML. Contratto, tokenizer e configurazione del modello vengono verificati all'avvio con le loro somme di controllo.
- L'AppImage porta la sua fonte di aggiornamento in formato GitHub: Gear Lever e l'installatore di pacchetti di CachyOS ricordano da dove viene.
- Una versione viene costruita solo se la suite di test passa sul commit etichettato.
- `SHA256SUMS` è firmato con cosign, ora SBOM anche per Windows e i due Mac. L'immagine Docker e l'AppImage sono circa 170 MB più piccole.

## Sotto il cofano

- Il codice è suddiviso in parti più piccole (servizio, finestra, interfaccia), il pacchetto svizzero è sostituibile, e ogni funzione porta tipi verificati da mypy.
- Nuovi test in un vero browser (Chromium): nessun errore nella console, parti nascoste davvero nascoste, focus da tastiera, larghezza da telefono senza scorrimento laterale. Copertura dei test: 79 %.
