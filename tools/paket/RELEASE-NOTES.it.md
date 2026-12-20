# MASCHERA 3.0.0

**MASCHERA restituisce ora interi documenti mascherati, nel loro formato, e non solo testo.** Il riconoscimento maschera inoltre per intero più identificativi, e i pacchetti sono più leggeri.

## L’essenziale

- **Interi documenti, mascherati nel loro formato.** Word, PDF, immagini, PowerPoint, Excel e OpenDocument, modelli compresi. La formattazione resta, ogni segnaposto è evidenziato in nero. Nei PDF e nelle immagini il valore riceve una barra nera e viene tolto, non solo coperto.
- **Con tag o oscurato.** Con i tag, la risposta di un’IA si può ripristinare. Oscurato, il file è destinato alle persone e non si può più ripristinare.
- **Anche i punti nascosti.** Intestazioni e piè di pagina, commenti, revisioni, schemi delle diapositive, note e testo nelle immagini vengono mascherati; autore e azienda vengono rimossi. Alla fine MASCHERA rilegge il file finito e avverte se contiene ancora un valore.
- **Immagini e scansioni** (PNG, JPEG, BMP, TIFF, GIF) vengono lette con il riconoscimento del testo.
- **Riconoscimento migliore.** Numeri di spedizione, numeri IVA esteri, un giorno della settimana davanti a una data, parole con trattino e mese con anno vengono ora mascherati per intero. Misurato come lavora l’app: 27 fughe invece di 36 su 2000 testi di esercizio, 0 invece di 3 sui documenti di riferimento.
- **Per altri programmi:** un’interfaccia e un server MCP. Strumenti di IA come Claude Desktop possono usare MASCHERA e vedono solo testo mascherato.
- **Pacchetti più leggeri senza PyTorch**, con gli stessi risultati.
- **Più facile da usare:** due viste invece di cinque passi. «Mascherare» mostra l’originale accanto al testo mascherato con il suo vocabolario; spesso il lavoro finisce qui. «Continuare con l’IA» mostra prompt, risposta e testo finale. Si passa dall’una all’altra in alto, una spunta verde segna il passo concluso, e «Riprendere nel prompt» porta direttamente alla seconda vista. Nella finestra stretta «Testo» e «Vocabolario» sono due schede, i messaggi sono banner in tre colori, e l’aiuto spiega le due viste e, per ogni formato, che cosa succede al file. I pulsanti principali colorati stanno sotto la loro scheda, e il tasto Tab segue la pagina così come la si vede.
- **Per le organizzazioni:** il registro del server indica solo il tipo di errore, mai un pezzo di testo.
