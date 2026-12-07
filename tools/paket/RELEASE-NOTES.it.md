# MASCHERA 2.8.0

**Pacchetti tracciabili, la finestra dell'applicazione riservata a sé stessa, e i nomi dopo un appellativo abbreviato riconosciuti.** I pacchetti per Windows, macOS, AppImage e Docker installano ormai solo pacchetti Python fissati con somma di controllo e contengono le licenze di tutto ciò che includono; Windows e macOS ricavano la distinta dei componenti dal pacchetto stesso. Il riconoscimento è preciso come in 2.7.0 (35 fughe su 2000 testi di esercizio, 6 sui documenti di riferimento).

## Riconoscimento

- **I nomi dopo un appellativo abbreviato** («M. Lenoir», «Fr. Meier», «Hrn. Zbinden», «RA Kurt Bühler») sono una persona, anche quando il modello li considera un'organizzazione. Finora restavano leggibili non appena le organizzazioni dovevano restare in chiaro. Dopo un appellativo al plurale questo vale anche per il secondo nome («MM. Dubois et Favre», «Herren Meier und Graf»).
- Un appellativo che il modello considera da solo un'organizzazione («Frau», «Monsieur») resta leggibile. Nell'intestazione di una lettera, dove il modello prende appellativo e nome insieme per un'organizzazione, l'appellativo può ancora diventare un segnaposto di organizzazione; nessun nome resta in chiaro.
- Se un'e-mail inoltrata non si può decodificare, un avviso lo segnala. Finora il suo testo grezzo passava senza una parola, e i nomi che conteneva non erano verificati.

## Interfaccia

- Prima di lasciare in chiaro organizzazioni o funzioni, un avviso spiega che il modello a volte include un nome in un risultato «nome, funzione, azienda», e che questi nomi restano allora leggibili.
- Se il file delle impostazioni non si può leggere, le impostazioni lo dicono invece di usare in silenzio i valori predefiniti.
- Formulazioni più professionali in menu, messaggi, guida, note legali, benvenuto e finestra di avvio, in tutte e quattro le lingue.
- «Segnalare un problema» riporta nelle informazioni di sistema gli ultimi cinque errori tecnici: ora, chiave e tipo, mai il loro testo. Restano in memoria e compaiono solo sul Suo computer.

## Sicurezza e pacchetti

- **Nella finestra dell'applicazione l'interfaccia appartiene solo a lei:** ogni avvio crea una chiave di sessione, e gli altri programmi sullo stesso computer vengono respinti. Le modalità server e browser restano invariate.
- **Pacchetti fissati con somma di controllo:** Windows, macOS, AppImage e Docker installano le loro dipendenze Python solo da liste bloccate (`tools/paket/sperre/`); il Flatpak era già fissato con somme di controllo. La stessa costruzione non prende più pacchetti diversi a seconda del giorno, e un file sostituito ferma la costruzione.
- Lo SBOM di Windows e macOS elenca ciò che si trova nel pacchetto, non l'intero ambiente di costruzione. L'immagine Docker porta una provenienza firmata (SLSA); il README mostra come verificarla.
- Windows, macOS, AppImage e Docker contengono i testi di licenza di tutte le librerie incluse in `lizenzen-dritter.txt`; nel Flatpak si trovano nei metadati di ogni libreria.
- Regole, modelli, preferenze e impostazioni sono leggibili solo da Lei e vengono scritti in un unico passo: se la scrittura si interrompe, il vecchio file resta intatto.
- Il servizio locale non risponde più all'indirizzo `0.0.0.0`; su Linux e macOS una pagina web estranea poteva raggiungerlo così.
- L'avvio verifica anche i pesi del modello rispetto al manifesto, non solo i file piccoli. Il pacchetto per Mac Intel, con il suo modello ONNX, è coperto da `SHA256SUMS`.
- Per il pacchetto Mac Intel, il codice sorgente elenca tutte le falle note del suo PyMuPDF 1.28.2 e se MASCHERA può raggiungerle.

## Sotto il cofano

- I rilievi dei controlli completi di **Google Gemini Neon** (in Antigravity), **Qwen3.8-27B** (in locale, in Unsloth Studio) e **Claude Opus 5.5** sono stati riprodotti e corretti con **Claude Code (Anthropic, Claude Opus 5.5)**, ciascuno con il proprio test.
- Il lettore di documenti, l'avvio della finestra e il pacchetto svizzero sono suddivisi in parti più piccole e con un nome. ESLint ora verifica l'interfaccia, ruff più classi di regole, e diversi test richiamano il codice invece di cercare nel suo testo.
- Il README mostra il flusso di lavoro come breve animazione.
- Il sito ha una nuova pagina in quattro lingue su come proteggere i documenti da ChatGPT & Co.: [www.maschera.ch/it/proteggere-documenti-chatgpt/](https://www.maschera.ch/it/proteggere-documenti-chatgpt/).
