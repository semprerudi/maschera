# MASCHERA 3.5.0

**Le tabelle e i moduli scansionati e le foto storte vengono ora letti, i file grandi sono pronti molto più in fretta, e una lacuna legata ai link nei PDF è chiusa.**

## L’essenziale

- **Riconoscimento migliore.** Un nuovo modello linguistico tralascia molto meno nelle tabelle e nelle note brevi e distingue meglio i cognomi come «Rossi» o «Winter» dalle parole comuni. Maschera meno spesso numeri e parole comuni. Una ditta come «Muster Bau AG» non è più scambiata per un luogo d’attinenza, e le etichette dei moduli come «Cassa malati» restano leggibili.
- **Download più leggero.** Il modello nei pacchetti pesa circa 390 MB in meno, con lo stesso risultato.
- **File modificati con i dati reali.** Se l’IA ha modificato un file intero (Word, PowerPoint, Excel, OpenDocument o testo), il nuovo pulsante «File» sotto la risposta vi reinserisce i dati reali e lo scarica.
- **Più file alla volta.** Si possono scegliere o trascinare fino a 30 file insieme. MASCHERA li legge come un unico testo, e la stessa persona riceve ovunque lo stesso segnaposto. Tutti i file si scaricano mascherati in uno ZIP, ciascuno nel proprio formato, e anche i file modificati si possono ripristinare insieme. Finora contava solo il primo file, senza avviso.
- **Nomi nel nome del file.** Se il nome del file contiene un nome mascherato, MASCHERA lo segnala dopo lo scaricamento. Così è possibile rinominare il file prima di passarlo ad altri.
- **Pagine web e file di dati.** I file HTML, XML, JSON, CSV e altri file di testo si possono scaricare mascherati nel proprio formato, non solo come testo.
- **Più tipi di file.** MASCHERA legge ora anche file RTF, HTML, XML, YAML, di calendario, di contatti e di sottotitoli, immagini WebP e AVIF e messaggi Outlook senza parte in testo semplice. I file TIFF con più pagine, come quelli degli scanner, ritornano come PDF annerito.
- **Lettere accentate in JSON.** Molti programmi scrivono «Müller» come `M\u00fcller` nei file JSON. Questi nomi non venivano riconosciuti e restavano leggibili. Ora vengono mascherati. È interessata la 3.1.0: mascherare di nuovo tali file.
- **Dati con un’etichetta.** Età, anno di nascita, religione, nazionalità, stato civile, professione, stipendio, numeri di cliente, di matricola e di polizza e dati simili in tabelle e moduli, per esempio «Religione: cattolica» o una colonna «Età», vengono ora mascherati in modo affidabile. Finora restavano spesso leggibili. È interessata la 3.1.0: ricontrollare tali file.
- **Indirizzi.** Un numero civico davanti alla via, come in «12, rue du Lac», viene ora mascherato insieme alla via.
- **PDF con link.** Nei PDF creati da Word la destinazione nascosta di un link, per esempio un indirizzo e-mail, poteva restare nel file mascherato. Non era visibile, ma leggibile con uno strumento PDF. È interessata la versione 3.1.0: questi file vanno mascherati di nuovo.
- **Tabelle, moduli e loghi scansionati.** Nelle tabelle scansionate con linee, nei moduli con linee punteggiate o una casella per lettera e nei piccoli loghi i nomi spesso non venivano letti e quindi non venivano mascherati, senza alcun avviso. Ora vengono letti. È interessata la versione 3.1.0: questi file vanno controllati di nuovo.
- **Scansioni e foto storte.** Vengono lette e annerite a qualsiasi angolo, per esempio una pagina fotografata a 45 gradi. Finora il limite era di circa 12 gradi.
- **Commenti e link in Excel, PowerPoint e OpenDocument.** Un nome presente solo in un commento, in una nota a piè di pagina, nell’indirizzo di un link, nella descrizione di un’immagine, in un elenco a discesa o in un grafico non veniva mascherato; MASCHERA chiedeva soltanto di verificare. Ora queste parti vengono lette e mascherate. È interessata la versione 3.1.0: mascherare di nuovo i file con commenti o link.
- **Word, PowerPoint, OpenDocument ed e-mail.** I nomi vengono ora mascherati anche nella descrizione di un link, nel testo spostato, nei campi Titolo e Autore e nelle anteprime delle tabelle. Gli accenti nelle e-mail con un set di caratteri indicato male vengono letti correttamente.
- **Numeri con un errore di battitura.** Un numero AVS, un IDI, un IBAN, un riferimento QR o un numero di carta nella forma abituale viene mascherato anche con una cifra sbagliata. Finora poteva restare per intero, per esempio in una tabella.
- **Lettere spaziate.** I nomi scritti come «Z u m s t e g», per esempio nelle intestazioni, vengono riconosciuti.
- **PDF a colonne.** Le parole divise a fine riga vengono lette come una sola. Meno parole comuni vengono mascherate per errore, e un nome diviso viene coperto per intero.
- **File grandi.** I documenti lunghi, le tabelle grandi e le presentazioni sono pronti molto più in fretta. Un file Excel di 10 000 righe si può ora salvare mascherato; finora un errore lo impediva.
- **PDF con password.** MASCHERA chiede ora la password e apre il file da sé. Né la password né il file aperto vengono salvati.
- **PDF d'archivio.** Un file PDF/A resta un file PDF/A dopo l'annerimento.
- **Più veloce con le immagini.** Le pagine PDF con testo e immagini vengono lette circa due volte più in fretta, e il file mascherato è pronto circa tre volte prima. I testi piccoli nelle immagini vengono riconosciuti meglio.
- **Meno parole mascherate senza motivo.** I frammenti di lettere che il riconoscimento crede di leggere in una foto ora vengono per lo più scartati, e i documenti con molte foto vengono letti più in fretta. Dopo una parola composta da un nome e da una cosa, la parola comune resta leggibile. Un numero di telefono spezzato a fine riga mantiene lo stesso segnaposto usato altrove.
- **File non supportati.** Un video o un file troppo grande viene rifiutato subito, senza prima caricarlo.
- **Caricamento del modello linguistico.** Se la connessione cade al primo avvio, MASCHERA riprende dal punto in cui si era fermato. Finora gli 1,2 GB ricominciavano da zero.
- **Rete lenta.** Se MASCHERA funziona su un server, la barra mostra ora quanta parte di un file grande è già stata trasferita. Finora sembrava che MASCHERA stesse ancora elaborando.
- **Telefono.** L’introduzione si sfoglia con il dito. La tabella di confronto non divide più le parole.
- **Tastiera.** L’aiuto, le note di versione e «Segnalare un problema» si usano ora interamente da tastiera e si chiudono con Esc. Il campo di testo è pronto subito, un link in cima alla pagina vi riporta, e ogni riquadro ha un titolo per i lettori di schermo.
- **Manifesti e programmi.** Le date come «5 – 8 MARZO 2026» vengono mascherate per intero. In un PDF i segnaposto restano nelle loro barre nere.
- **Vocabolario con password.** Il file del vocabolario salvato contiene i dati reali. Ora si può cifrare con una password. Senza la password non si potrà mai più aprire.
- **Aiuto.** Una nuova panoramica mostra in quale forma torna ogni file, quali possono riavere i dati reali e che cosa non funziona. Spiega anche che cosa è possibile con scansioni e foto, e dove compaiono commenti e grafici.
- **Server proprio.** Una scansione grande si interrompeva dopo cinque minuti, anche se può durare di più. L’immagine Docker ora aspetta 15 minuti. Se il proxy è stato configurato a mano, impostare `OAUTH2_PROXY_UPSTREAM_TIMEOUT` su `900s`.
- **File manipolati.** Un’e-mail, una pagina web o un file di contatti manipolato poteva occupare MASCHERA per più di un’ora. Ora viene letto subito. È interessata anche la versione 3.1.0.
