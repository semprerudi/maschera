# MASCHERA 2.9.2

**MASCHERA per le organizzazioni: un server, impostazioni proprie per ogni utente e regole stabilite dall'informatica.** Dietro un proxy di autenticazione, ogni utente mantiene i propri modelli, regole e impostazioni. L'informatica può disattivare la ricerca di aggiornamenti, far mascherare sempre determinati tag, fissare l'elenco dei servizi di IA e aggiungere regole centrali, e l'interfaccia mostra apertamente queste regole. Una scheda tecnica e una guida al server in tedesco e in inglese descrivono che cosa passa dove e come verificarlo. Il riconoscimento è preciso come nella 2.8.0 (36 fughe su 2000 testi di esercitazione, 6 sui documenti di riferimento), e meno nomi vengono scambiati per organizzazioni.

## Per le organizzazioni

- **Impostazioni proprie per ogni utente su un server condiviso.** Se MASCHERA funziona dietro un proxy di autenticazione, `MASCHERA_BENUTZER_KOPF` indica l'intestazione che porta il nome utente. Ogni utente ha allora i propri modelli, regole, preferenze di testo in chiaro e impostazioni, in una cartella che solo il servizio può leggere. Senza un'intestazione valida, il servizio respinge la richiesta invece di ripiegare su una cartella comune.
- **Regole stabilite dall'informatica** da una cartella in sola lettura (`MASCHERA_VORGABEN`, altrimenti `/etc/maschera`): nessuna ricerca di aggiornamenti, tag che non devono mai restare in chiaro, un avviso con un link, un elenco fisso di servizi di IA e regole centrali che valgono anche se un utente disattiva le proprie. Una regola errata dell'informatica ferma l'avvio invece di essere ignorata.
- **L'interfaccia mostra queste regole** invece di rifiutare solo al salvataggio: la ricerca di aggiornamenti sparisce dal menu, i tag obbligatori sono bloccati (anche per «Rimuovere»), i servizi fissi non si possono modificare e l'avviso dell'informatica compare sopra il campo di immissione, nella lingua dell'interfaccia.
- Una regola personale che riprende l'identificativo o il segnaposto di una regola dell'informatica viene respinta al salvataggio, invece di essere annunciata come salvata e poi ignorata.
- **Scheda tecnica e guida al server** in tedesco e in inglese ([DATASHEET.md](https://github.com/semprerudi/maschera/blob/main/docs/DATASHEET.md), [SERVER_SETUP.md](https://github.com/semprerudi/maschera/blob/main/docs/SERVER_SETUP.md)): flussi di dati, che cosa viene salvato, accesso tramite il proxy di autenticazione, container, catena di fornitura e limiti, con comandi per verificare ogni punto.

## Riconoscimento

- I risultati della forma «nome, funzione, ditta» vengono divisi alle virgole, e il nome diventa una persona. Su 2000 testi di esercitazione, 262 nomi invece di 368 sono classificati come organizzazione.
- L'appellativo nell'intestazione di una lettera resta leggibile invece di diventare un segnaposto di organizzazione in tutta la lettera, come annunciato con la 2.8.0.

## Sicurezza

- I documenti caricati non toccano più il disco: restano in memoria e arrivano al processo di lettura tramite una pipe.
- «Aprire nel browser» consegna al browser un token monouso invece della chiave di sessione, che altrimenti poteva comparire nell'elenco dei processi.
- Il controllo dei PDF legge ogni flusso compresso come la libreria PDF. Ciò che non riesce a leggere viene respinto, non lasciato passare.
- I lettori di documenti sono stati sottoposti a fuzzing. Un'intestazione e-mail guasta o un file Word o Outlook danneggiato danno ora un messaggio chiaro in quattro lingue invece di un errore.
- Il download del modello e la ricerca di aggiornamenti passano solo tramite https.
- Ogni file della versione porta un'attestazione di provenienza firmata (SLSA), non solo l'immagine Docker.

## Correzioni

- Regole personali in un altro formato (`patterns:` invece di `rules:`) vengono ora respinte invece di essere salvate come zero regole. Il messaggio al salvataggio indica il numero di regole caricate (segnalazione n. 24).

## Dietro le quinte

- I rilievi dei controlli di **Claude Opus 5.5** (del candidato 2.8.0 e della strategia complessiva) e di **Google Gemini Neon** (in Antigravity) sono stati riprodotti e corretti con **Claude Code (Anthropic, Claude Opus 5.5)**, ciascuno con il proprio test.
- I test su GitHub girano esattamente sulle versioni dei pacchetti fornite. mypy verifica il nucleo in modo rigoroso, e un OpenSSF Scorecard e un controllo di publiccode.yml girano a ogni modifica.
- Le versioni 2.9.0 e 2.9.1 sono state etichettate ma non distribuite. Per la 2.9.0: il test di fumo dei pacchetti Windows e macOS si è fermato perché le sue lettere di riferimento mostravano ancora il mascheramento della 2.8.0. Questa versione ha lo stesso contenuto, con il riferimento aggiornato; il confronto ora gira anche prima di ogni versione. Per la 2.9.1, il controllo di stile ruff ha trovato una direttiva superflua; ora gira anche prima di ogni versione.
- Un modello delle minacce in inglese: [THREAT_MODEL.md](https://github.com/semprerudi/maschera/blob/main/docs/THREAT_MODEL.md).
- Il pacchetto per Mac Intel terminerà con l'ultima versione prima che GitHub ritiri le sue macchine Intel (verso agosto 2027); per questi Mac resta Docker.
