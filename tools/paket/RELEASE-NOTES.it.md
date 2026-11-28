# MASCHERA 2.5.1

**Aggiornamento di sicurezza e affidabilità, per favore aggiorna.** Sei verifiche indipendenti di un secondo modello di IA, **Google Gemini 4 Neon High** (in Antigravity), hanno trovato punti deboli nella lettura di PDF, Word ed e-mail. Ogni constatazione è stata riprodotta e corretta con **Claude Code (Anthropic, Claude Opus 5.5)**, ciascuna con un proprio test.

- **PDF:** PyMuPDF 2.2 con Brotli 1.2.1, che non ha più la falla CVE-2026-111497, solo il nucleo, senza i pacchetti aggiuntivi che porterebbero onnxruntime. Eccezione: PyMuPDF 2.x non esiste per i Mac Intel, il pacchetto Mac Intel mantiene 1.28.2 come in 2.5.0, protetto dal controllo preliminare contro i PDF Brotli e dal processo separato. PDF e Word vengono ora letti in un **processo separato** con un limite di tempo (e di memoria su Linux e in Docker): un file danneggiato o preparato si ferma lì, non nell'app. Il controllo preliminare contro Brotli chiude altre falle.
- **Word:** un file con una dimensione falsificata nello ZIP o con tabelle annidate in profondità poteva riempire la memoria. Ora non più.
- Un **sito web estraneo** aperto nello stesso browser non può più avviare nulla in MASCHERA: i POST e PUT di altri siti vengono rifiutati.
- Un input errato all'API dà un rifiuto invece di un arresto. Le risposte non contengono più percorsi del server.
- Chi aveva confermato un **tipo particolarmente sensibile** in chiaro non poteva più mascherare. Corretto.
- **Più grafie** vengono mascherate per intero: IBAN in minuscolo, in gruppi disuguali, su un a capo o con « - », e-mail con accento o apostrofo, telefono con «(0)», AVS con trattini o barre, targhe in due gruppi, Amex e Diners, importi come «280 CHF», «350.- Fr.», «EUR 12.500,00» o «Frs. 1'200.–», riferimento QR e IDI in altre grafie. Se due rilevamenti si sovrappongono, il resto resta mascherato; anche un ruolo familiare subito prima di un nome.
- Su 2000 casi sintetici: tasso di fuga 0,15 % invece di 0,16 %, F1 0,900. I documenti di riferimento restano a 6 fughe.
- **Word** legge correttamente campi modulo, caselle di testo, formule e tabelle annidate, anche in Strict Open XML, e segnala ciò che non legge. **E-mail** legge per intero i messaggi inoltrati, tutte le parti di testo, gli inviti, Reply-To, Bcc e le intestazioni ripetute. **Outlook** mostra data, indirizzo del mittente, Bcc e destinatari. **PDF** segnala pagine scansionate, note, allegati, link e-mail e metadati.
- I file di testo in UTF-16 vengono letti correttamente, i file binari con nome sbagliato rifiutati.
- Vista stretta: ogni riquadro occupa quattro quinti dell'altezza libera, vuoto o pieno; del successivo si vede l'ultimo quinto. In vista larga i passaggi stanno al centro, «Nuovo» a sinistra. Mascherare a mano non danneggia più i segnaposto.
- **Test:** generatori di varianti producono tutte le combinazioni per i numeri (tipo, separatore, lingua), le e-mail annidate e le grafie del filtro PDF, invece di singoli casi.
