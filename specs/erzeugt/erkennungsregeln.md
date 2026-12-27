<!-- Erzeugt von tools/specs_bauen.py aus dem Code. Nicht von Hand aendern. -->

# Erkennungsregeln

Quelle: `packs/ch/patterns.yaml`. Stufe 1: das Muster findet Kandidaten, die Prüfsumme entscheidet. Stufe 2: das Muster findet Kandidaten, der Anker entscheidet.

## AHVN13

```yaml
stage: 1
pattern: 756[.\s/‐-―-]?\d{4}[.\s/‐-―-]?\d{4}[.\s/‐-―-]?\d{2}(?!\d)
validator: AHVN13
```

## AHVN13_ETIKETT

```yaml
tag: AHVN13
stage: 2
pattern: 756[.\s/‐-―-]?\d{4}[.\s/‐-―-]?\d{4}[.\s/‐-―-]?\d{2}(?!\d)
anchor_window: 40
anchor_same_line: true
anchor:
  required: true
  words:
  - AHV
  - AHV-Nr
  - AHV-Nummer
  - AHVN13
  - Sozialversicherungsnummer
  - Versichertennummer
  - AVS
  - N° AVS
  - numéro AVS
  - numero AVS
  - numéro d'assuré
  - numero d'assicurato
  - social security number
  - OASI
```

## AHVN13_FORM

```yaml
tag: AHVN13
stage: 2
pattern: (?<![\d.])756(?:\.\d{4}\.\d{4}\.\d{2}|\s\d{4}\s\d{4}\s\d{2}|-\d{4}-\d{4}-\d{2})(?!\d)
```

## UID_FORM

```yaml
tag: UID
stage: 2
pattern: (?<![A-Za-z0-9])CHE[‐-―-]\d{3}\.\d{3}\.\d{3}(?!\d)
```

## QR_REFERENCE_FORM

```yaml
tag: QR_REFERENCE
stage: 2
pattern: (?<!\d)\d{2}(?:[ \xA0]\d{5}){5}(?!\d)
```

## IBAN_FORM

```yaml
tag: IBAN
stage: 2
pattern: (?<![A-Za-z0-9])(?:(?:CH|LI)\d{2}(?:[ \xA0][0-9A-Z]{4}){4}[ \xA0][0-9A-Z]|(?:CH|LI)\d{7}[0-9A-Z]{12}|DE\d{2}(?:[
  \xA0]\d{4}){4}[ \xA0]\d{2}|AT\d{2}(?:[ \xA0]\d{4}){4}|(?:FR|IT)\d{2}(?:[
  \xA0][0-9A-Z]{4}){5}[ \xA0][0-9A-Z]{3})(?![A-Za-z0-9])
```

## CREDITCARD_FORM

```yaml
tag: CREDITCARD
stage: 2
pattern: (?<![\d-])(?:4\d{3}|5[1-5]\d{2})(?:(?:[ \xA0]\d{4}){3}|(?:-\d{4}){3})(?![\d-])
```

## UID

```yaml
stage: 1
flags: i
pattern: CHE[\s‐-―-]?\d{3}[.\s‐-―-]?\d{3}[.\s‐-―-]?\d{3}(?:\s?(?:MWST|TVA|IVA|HR))?
validator: UID
```

## QR_REFERENCE

```yaml
stage: 1
pattern: (?<!\d)\d{2}(?:[\s.‐-―-]?\d{5}){5}(?!\d)
validator: QR_REFERENCE
```

## GLN

```yaml
stage: 1
pattern: (?<![\d.])(?:\d{13}|\d{3,4}(?:[.\s‐-―-]\d{1,4}){2,4})(?![\d])
validator: GLN
anchor_window: 60
anchor:
  required: true
  words:
  - GLN
  - Global Location Number
  - Medizinalperson
  - MedReg
  - numéro GLN
  - numero GLN
```

## CREDITCARD

```yaml
stage: 1
pattern: (?<![\d-])(?:(?:4\d{3}|5[1-5]\d{2}|2[2-7]\d{2}|3[47]\d{2}|36\d{2}|6011)[\s.‐-―-]?\d{4}[\s.‐-―-]?\d{4}[\s.‐-―-]?\d{2,4}|3[47]\d{2}[\s‐-―-]?\d{6}[\s‐-―-]?\d{5}|3(?:0[0-5]|[689]\d)\d[\s‐-―-]?\d{6}[\s‐-―-]?\d{4})(?![\d-])
validator: CREDITCARD
```

## EGID

```yaml
stage: 2
pattern: (?<!\d)\d{3,9}(?!\d)
anchor_same_line: true
anchor_window: 45
anchor:
  required: true
  words:
  - EGID
  - Gebäudeidentifikator
  - Gebaeudeidentifikator
  - eidg. Gebäudenummer
  - identificateur fédéral de bâtiment
  - identificateur de bâtiment
  - identificatore federale dell'edificio
  - identificatore dell'edificio
  - federal building identifier
  - building identifier
```

## EWID

```yaml
stage: 2
pattern: (?<!\d)\d{1,3}(?!\d)
anchor_same_line: true
anchor_window: 40
anchor:
  required: true
  words:
  - EWID
  - Wohnungsidentifikator
  - eidg. Wohnungsnummer
  - identificateur de logement
  - identificatore di abitazione
  - dwelling identifier
```

## MUNICIPALITY_ID

```yaml
stage: 2
pattern: (?<!\d)\d{1,4}(?!\d)
anchor_same_line: true
anchor_window: 45
anchor:
  required: true
  words:
  - BFS-Nr
  - BFS-Nummer
  - BFS Nr
  - Gemeindenummer
  - Gemeinde-Nr
  - numéro OFS
  - no OFS
  - numero UST
  - FSO number
  - municipality number
```

## INSURANCE_CARD

```yaml
stage: 2
pattern: (?<!\d)80756\d{15}(?!\d)
```

## PHONE

```yaml
stage: 2
pattern: (?<!\d)(?<!\d[.,'’])(?:\+41|0041|0)(?:[^\S\t]|[./‐-―-])?(?:\(0\)(?:[^\S\t]|[./‐-―-])?)?\(?\d{2}\)?(?:[^\S\t]|[./‐-―-])?\d{3}(?:[^\S\t]|[./‐-―-])?\d{2}(?:[^\S\t]|[./‐-―-])?\d{2}(?!\d)
```

## PLATE

```yaml
stage: 2
pattern: (?<![A-Z])(?:AG|AI|AR|BE|BL|BS|FR|GE|GL|GR|JU|LU|NE|NW|OW|SG|SH|SO|SZ|TG|TI|UR|VD|VS|ZG|ZH)(?:[^\S\r\n\t]|[·-])?(?:\d{1,3}[
  '’]\d{3}|\d{1,6})(?!\d|[.,]\d{1,2}(?!\d))
```

## ZIPCODE

```yaml
stage: 2
pattern: (?<!\d)(?<!\d[.,'’])(?:[1-8]\d{3}|9[0-5]\d{2}|96[0-8]\d|969[0-9])(?=[
  \t]+(?!Franken|Fr\.|CHF|francs?|franchi)(?!(?:Stück|Stk|Exemplare[n]?|Tonnen|Litern?|Kilometern?|Metern?|Kilogramm|Kilowatt|Kilowattstunden|Stunden|Minuten|Tagen?|Jahren?|Punkten?|Personen|Besuchern?|Besucherinnen|Besuchenden?|Einwohnern?|Einwohnerinnen|Mitarbeitenden?|Mitarbeitern?|Mitgliedern?|Teilnehmern?|Teilnehmenden?|Zuschauern?|Quadratmetern?|Kubikmetern?|Aktien)(?![\w-]))[A-ZÄÖÜÉÈÀÂÊÎÔÛÇ][a-zäöüàéèêîôûç])
```

## AMOUNT

```yaml
stage: 2
pattern: (?:CHF|SFr\.|Frs\.?|Fr\.|EUR|€)\s?(?:\d{1,3}(?:['’\s,.]\d{3})+|\d+)(?:[.,]\d{1,2}(?!\d)|[.,]--|\.[-–](?!\d))?|(?:\d{1,3}(?:['’\s,.]\d{3}){1,6}|\d{1,30})(?:[.,]\d{1,2}(?!\d))?\s?(?:Franken|franchi|francs|franc)(?![A-Za-zÀ-ÿ])|(?:\d{1,3}(?:['’\s,.]\d{3}){1,6}|\d{1,30})(?:[.,]\d{1,2}(?!\d)|[.,]--|\.[-–])?\s?(?:CHF|SFr\.|Frs\.?|Fr\.|EUR|€)(?![A-Za-zÀ-ÿ])(?!\s?\d)
anchor_window: 45
anchor_not:
- Freibetrag
- Höchstbetrag
- Mindestbetrag
- Grundbedarf
- Ansatz
- Pauschale
- Gebühr
- Tarif
- franchise
- franchigia
- émolument
- emolument
- emolumento
- tassa
- forfait
- Beitragsansatz
- montant maximal
- montant minimal
- importo massimo
- importo minimo
- allowance
- tax-free
- fee
- flat rate
- maximum amount
- minimum amount
- deductible
```

## PERMIT_TYPE

```yaml
stage: 2
pattern: (?:Ausweis|Bewilligung|permis|permesso|permit)\s+(?:Ci|[BCLGFNS])(?![\w])
flags: i
```

## PERMIT_TYPE_ETIKETT

```yaml
tag: PERMIT_TYPE
stage: 2
pattern: (?:(?<=[:=(\t])|(?<=[:=(\t]\s)|(?<=[:=(\t]\s\s))(?<!Punkt \()(?<!Ziff\.
  \()(?<!lit\. \()(?<!point \()(?<!punto \()(?<!item \()(?:Ci|[BCLGFNS])(?![\w'’/]|\.\s*\d)
anchor_window: 40
anchor_max_distance: 14
anchor:
  required: true
  words:
  - Ausweis
  - Ausweiskategorie
  - Ausweisart
  - Bewilligung
  - Bewilligungsart
  - Bewilligungskategorie
  - permis
  - permis de séjour
  - permis d'établissement
  - autorisation de séjour
  - permesso
  - permesso di soggiorno
  - permesso di dimora
  - permesso di domicilio
  - permit
  - Schutzstatus
  - Aufenthaltstitel
  - Ausländerkategorie
  - statut de protection
  - titre de séjour
  - statuto di protezione
  - titolo di soggiorno
  - protection status
  - residence title
```

## IDDOC

```yaml
stage: 2
pattern: (?<![A-Z0-9])[A-Z]\d{7}(?![A-Z0-9])
anchor_window: 50
anchor:
  required: false
  words:
  - Pass
  - Passnummer
  - Reisepass
  - Identitätskarte
  - Ausweisnummer
  - passeport
  - carte d'identité
  - passaporto
  - carta d'identità
  - passport
  - ID card
```

## ZSR_RCC

```yaml
stage: 2
pattern: (?<![A-Z0-9])[A-Z]\d{4}\.?\d{2}(?![A-Z0-9])
anchor_window: 50
anchor:
  required: true
  words:
  - ZSR
  - ZSR-Nr
  - Zahlstellenregister
  - RCC
  - registre des codes-créanciers
  - registro dei codici creditori
  - santésuisse
```

## PATIENT_ID

```yaml
stage: 2
pattern: '[A-Z0-9][A-Z0-9./-]{3,19}'
anchor_window: 40
anchor:
  required: true
  words:
  - Patientennummer
  - Patienten-Nr
  - Patienten-ID
  - Fallnummer
  - numéro de patient
  - numéro du patient
  - numero paziente
  - patient number
  - patient ID
```

## CASE_ID

```yaml
stage: 2
pattern: '[A-Z]{2,6}[-/][0-9]{2,4}[-/][0-9]{2,6}|[0-9]{4}[-/][0-9]{3,6}'
anchor_window: 40
anchor:
  required: false
  words:
  - Dossier
  - Geschäftsnummer
  - Geschäfts-Nr
  - Aktenzeichen
  - Referenz
  - numéro de dossier
  - numero d'incarto
  - case number
  - file number
```

## CASE_ID_ETIKETT

```yaml
tag: CASE_ID
stage: 2
pattern: (?<![\w./-])(?=[A-Za-z0-9./_-]*\d)[A-Za-z0-9](?:[A-Za-z0-9./_-]*[A-Za-z0-9])?
anchor_window: 40
anchor_max_distance: 4
anchor:
  required: true
  words:
  - Aktenzeichen
  - Az
  - Geschäftsnummer
  - Geschäfts-Nr
  - Dossier-Nr
  - Dossiernummer
  - Verfahrensnummer
  - Verfahrens-Nr
  - Fallnummer
  - Fall-Nr
  - Unser Zeichen
  - Ihr Zeichen
  - N° de dossier
  - numéro de dossier
  - numéro de procédure
  - référence
  - numero d'incarto
  - numero di pratica
  - incarto
  - case number
  - file number
  - reference no
  - Sendungsnummer
  - Sendungs-Nr
  - Trackingnummer
  - Tracking-Nr
  - numéro d'envoi
  - numéro de suivi
  - numero di spedizione
  - numero di tracciamento
  - tracking number
  - tracking no
```

## CASE_ID_MWST_EU

```yaml
tag: CASE_ID
stage: 2
pattern: (?<![A-Za-z0-9])(?:AT|BE|BG|CY|CZ|DE|DK|EE|EL|ES|FI|FR|GB|HR|HU|IE|IT|LT|LU|LV|MT|NL|PL|PT|RO|SE|SI|SK|XI)(?=(?:[
  .]?[0-9A-Z]){8})(?:[ .]?(?=[0-9A-Z]*[0-9])[0-9A-Z]+){1,5}(?![A-Za-z0-9])
anchor_same_line: true
anchor_window: 40
anchor_max_distance: 8
anchor:
  required: true
  words:
  - USt-Id
  - USt-IdNr
  - UStId
  - Umsatzsteuer-Identifikationsnummer
  - Umsatzsteuer-ID
  - MWST-Nr
  - MwSt-Nr
  - TVA
  - TVA intracommunautaire
  - numéro de TVA
  - Partita IVA
  - P.IVA
  - P. IVA
  - VAT
  - BTW
```

## PARCEL

```yaml
stage: 2
pattern: (?<!\d)\d{1,5}(?:[.-]\d{1,3})?(?!\d)
anchor_same_line: true
anchor_window: 40
anchor:
  required: true
  words:
  - Parzelle
  - Parzellen-Nr
  - Grundstück
  - Grundstücks-Nr
  - Liegenschaft
  - parcelle
  - bien-fonds
  - particella
  - fondo
  - parcel
  - plot
```

## PLACE_OF_ORIGIN

```yaml
stage: 2
pattern: '[A-ZÄÖÜÀÉÈ][\wäöüàéèêîôûç.''’/-]{1,40}(?:[ ](?:[A-ZÄÖÜÀÉÈ][\wäöüàéèêîôûç.''’/-]{0,40}|(?:de|di|du|da|dal|des|dei|degli|della|dello|la|le|les|el|am|im|an|der|dem|den|auf|bei|ob|vor|unter|ausser|sur|sous|sopra|sotto|en|aux|au|à|in|et|ed|e)(?=[
  -]))){0,4}(?:\s\([^()]{0,60}(?:\([^()]{0,60}\)[^()]{0,60}){0,3}\))?\s(?:AG|AI|AR|BE|BL|BS|FR|GE|GL|GR|JU|LU|NE|NW|OW|SG|SH|SO|SZ|TG|TI|UR|VD|VS|ZG|ZH)(?![A-Za-z])'
anchor_window: 60
anchor_after: true
anchor_max_distance: 4
anchor:
  required: true
  words:
  - Heimatort
  - heimatberechtigt
  - Bürgerort
  - Buergerort
  - Bürgerrecht
  - von
  - lieu d'origine
  - originaire de
  - droit de cité
  - luogo di origine
  - attinente
  - place of origin
  - luogo di attinenza
  - Heimatorte
  - lieu d'origine
  - lieux d'origine
  - luoghi di attinenza
  - places of origin
```

## DATE

```yaml
stage: 2
flags: i
pattern: (?<!gesetz vom )(?<!gesetzes vom )(?<!verordnung vom )(?<!verordnungen
  vom )(?<!beschluss vom )(?<!abkommen vom )(?<!reglement vom )(?<!richtlinie
  vom )(?<!weisung vom )(?<!kreisschreiben vom )(?<!loi du )(?<!loi fédérale
  du )(?<!ordonnance du )(?<!arrêté du )(?<!règlement du )(?<!directive
  du )(?<!convention du )(?<!legge del )(?<!legge federale del )(?<!ordinanza
  del )(?<!decreto del )(?<!regolamento del )(?<!direttiva del )(?<!convenzione
  del )(?<!act of )(?<!regulation of )(?<!directive of )(?<![\d.])(?:[0-3]?\d[./-][0-1]?\d[./-](?:\d{4}|\d{2})|\d{4}-[0-1]\d-[0-3]\d|[0-3]?\d\.?\s(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|May|June|July|August|September|October|November|December)\s\d{4})(?!\d)(?!\.\d)
```

## DATE_WOCHENTAG

```yaml
tag: DATE
stage: 2
flags: i
pattern: (?<![\w.])(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Mo|Di|Mi|Do|Fr|Sa|So|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lun|mar|mer|jeu|ven|sam|dim|lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?=\.?,?\s+(?:[0-3]?\d[./-][0-1]?\d[./-](?:\d{4}|\d{2})|[0-3]?\d\.?\s(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|May|June|July|September|October|December|Jan|Feb|Mär|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Okt|Oct|Nov|Dez|Dec|janv|févr|avr|juil|sept|oct|déc|genn|febb|magg|giu|lug|ago|sett|ott|dic)\.?\s\d{4})(?!\d)(?!\.\d))
```

## DATE_ANLASS

```yaml
tag: DATE
stage: 2
flags: i
pattern: (?<!gesetz vom )(?<!gesetzes vom )(?<!verordnung vom )(?<!verordnungen
  vom )(?<!beschluss vom )(?<!abkommen vom )(?<!reglement vom )(?<!richtlinie
  vom )(?<!weisung vom )(?<!kreisschreiben vom )(?<!loi du )(?<!loi fédérale
  du )(?<!ordonnance du )(?<!arrêté du )(?<!règlement du )(?<!directive
  du )(?<!convention du )(?<!legge del )(?<!legge federale del )(?<!ordinanza
  del )(?<!decreto del )(?<!regolamento del )(?<!direttiva del )(?<!convenzione
  del )(?<!act of )(?<!regulation of )(?<!directive of )(?:(?<![\d.,/-])[0-3]?\d\.?\s?(?:-|–|—|bis|au|al|to)\s?[0-3]?\d\.?\s?(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|(?-i:May|MAY)|June|July|October|December)|(?<![\d.,/-])[0-3]?\d\.(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|(?-i:May|MAY)|June|July|October|December)|(?:(?<=Mo
  — )|(?<=Di — )|(?<=Mi — )|(?<=Do — )|(?<=Fr — )|(?<=Sa — )|(?<=So —
  )|(?<=Mo – )|(?<=Di – )|(?<=Mi – )|(?<=Do – )|(?<=Fr – )|(?<=Sa – )|(?<=So
  – )|(?<=Mo - )|(?<=Di - )|(?<=Mi - )|(?<=Do - )|(?<=Fr - )|(?<=Sa -
  )|(?<=So - )|(?<=Mo, )|(?<=Di, )|(?<=Mi, )|(?<=Do, )|(?<=Fr, )|(?<=Sa,
  )|(?<=So, ))[0-3]?\d\.?\s?(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|(?-i:May|MAY)|June|July|October|December))(?!\w)(?:\s\d{4}|\s\d{2}(?!\d|[.:]\d|\s?(?:Uhr|h)\b))?
```

## DATE_ANLASS_WOCHENTAG

```yaml
tag: DATE
stage: 2
flags: i
pattern: (?<![\w.])(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Mo|Di|Mi|Do|Fr|Sa|So)(?=\.?,?\s?[—–-]?\s?[0-3]?\d\.?\s?(?:Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember|janvier|février|fevrier|mars|avril|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre|January|February|March|(?-i:May|MAY)|June|July|October|December)(?!\w))
```

## TIME_SPANNE

```yaml
tag: TIME
stage: 2
flags: i
pattern: (?<![\d.,:/-])(?:[01]?\d|2[0-4])(?:[:.][0-5]\d)?(?=\s?(?:-|–|bis)\s?(?:[01]?\d|2[0-4])(?:[:.][0-5]\d)?\s?Uhr\b)
```

## DATE_MONAT_JAHR

```yaml
tag: DATE
stage: 2
pattern: (?<![\d.,/])(?:0?[1-9]|1[0-2])[./](?:19|20)\d{2}(?![\d/]|[.,]\d)
```

## DATE_MONAT_KURZ

```yaml
tag: DATE
stage: 2
flags: i
pattern: (?<![\d.,/])(?:0[1-9]|1[0-2])[./]\d{2}(?![\d/]|[.,]\d)
anchor_window: 30
anchor_same_line: true
anchor_max_distance: 3
anchor_ganzes_wort: true
anchor:
  required: true
  words:
  - Stand
  - Ausgabe
  - gültig
  - gültig ab
  - gültig bis
  - per
  - seit
  - bis
  - Datum
  - Monat
  - état
  - état au
  - au
  - édition
  - valable
  - dès
  - depuis
  - jusqu'au
  - stato
  - edizione
  - valido
  - dal
  - al
  - fino al
  - as of
  - issue
  - edition
  - valid
  - since
  - until
  - date
```

## USERNAME

```yaml
stage: 2
pattern: (?<=/home/)[a-z][a-z0-9._-]{3,30}|(?<=\\Users\\)[A-Za-z][A-Za-z0-9._-]{3,30}|(?<![A-Za-z0-9])[A-Z]{2,6}\\[a-z][a-z0-9._-]{3,30}
flags: ''
```

## USERNAME_ETIKETT

```yaml
tag: USERNAME
stage: 2
pattern: (?<![^\s:=])[A-Za-z][A-Za-z0-9._-]{3,30}
anchor_window: 30
anchor_same_line: true
anchor_max_distance: 3
anchor:
  required: true
  words:
  - Benutzername
  - Benutzerkonto
  - Anmeldename
  - Kontoname
  - Login
  - Username
  - User-ID
  - Userid
  - nom d'utilisateur
  - identifiant
  - nome utente
```

## USERNAME_NETZ

```yaml
tag: USERNAME
stage: 2
pattern: (?<![^\s:=@])(?=[A-Za-z]*[._0-9][A-Za-z0-9])[A-Za-z][A-Za-z0-9._-]{2,29}[A-Za-z0-9]
anchor_window: 20
anchor_same_line: true
anchor_max_distance: 3
anchor:
  required: true
  words:
  - Skype
  - Instagram
  - Insta
  - Telegram
  - Threema
  - TikTok
  - Snapchat
  - Discord
  - Twitter
  - Facebook
  - LinkedIn
  - Xing
```

## EMAIL

```yaml
stage: 2
pattern: '[\w.%+''’-]{1,100}@[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}'
```

## URL

```yaml
stage: 2
pattern: https?://[^\s<>"]*[^\s<>",.;:!?)]|www\.[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s<>"]*[^\s<>",.;:!?)])?
```

## IPADDRESS

```yaml
stage: 2
pattern: (?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)(?![\d.])|(?<![:\w])(?:[A-Fa-f0-9]{1,4}:){7}[A-Fa-f0-9]{1,4}(?![:\w])|(?<![:\w])(?=[A-Fa-f0-9:]*[A-Fa-f0-9])(?:[A-Fa-f0-9]{1,4}(?::[A-Fa-f0-9]{1,4})*)?::(?:[A-Fa-f0-9]{1,4}(?::[A-Fa-f0-9]{1,4})*)?(?![:\w])
```

## ORG_FIRMA

```yaml
tag: ORG
stage: 2
pattern: \b[A-ZÄÖÜÀ-Þ][\w.'’-]{0,40}(?:[ \t]*[&+][ \t]*|[ \t]+(?:und|and|et|e)[
  \t]+)[A-ZÄÖÜÀ-Þ][\w.'’-]{0,40}(?:[ \t]+[A-ZÄÖÜÀ-Þ][\w.'’-]{0,40}){0,2}[
  \t]+(?:AG|SA|SpA|GmbH|Sàrl|Sarl|Sagl|Ltd|LLC|Inc|KlG|KmG|Genossenschaft|Stiftung|Verein|Anstalt|Holding|Treuhand)\b
```

## ORG_BEHOERDE_BUND

```yaml
tag: ORG
stage: 2
pattern: (?:(?:Bundesamt|Staatssekretariat|Bundesanwaltschaft|Eidgenössisches[
  \t]+Departement|Federal[ \t]+Office|Federal[ \t]+Department)(?:[ \t]+(?:für|fuer|for|of|des|and|und)\b)?(?:[
  \t]+(?:[A-ZÄÖÜÀ-Þ][A-Za-zÄÖÜÀ-Þäöüà-ÿ'’-]+|(?:für|fuer|for|of|des|and|und)\b)){1,4}|(?:Office[
  \t]+fédéral|Secrétariat[ \t]+d.État|Département[ \t]+fédéral|Ufficio[
  \t]+federale|Segreteria[ \t]+di[ \t]+Stato|Dipartimento[ \t]+federale)(?:[
  \t]+(?:di|de|del|della|dello|delle|degli|dei|des|du|aux|au|à|per|et|e)\b)?(?:[
  \t]+(?:[A-ZÄÖÜÀ-Þ][A-Za-zÄÖÜÀ-Þäöüà-ÿ'’-]+|(?:la|le|les|aux|au|du|des|de|di|del|della|dello|delle|degli|dei|et|e|per|à)\b|(?:l['’])?(?:approvvigionamento|approvisionnement|communications|intellectuelle|pianificazione|assicurazioni|communication|comunicazione|comunicazioni|constructions|contributions|contribuzioni|développement|environnement|cooperazione|informatique|statistiques|agricoltura|agriculture|alimentaire|aménagement|coopération|costruzioni|informatica|innovazione|istituzioni|medicamenti|mensuration|misurazione|médicaments|popolazione|statistique|topographie|veterinario|vétérinaire|abitazioni|alimentare|assurances|educazione|formazione|frontières|habitation|innovation|logistique|metrologia|migrations|migrazione|métrologie|patrimoine|patrimonio|population|protection|protezione|statistica|territoire|territorio|topografia|transports|étrangères|armamenti|aviazione|commercio|formation|giustizia|gestion|gestione|contrôle|controllo|surveillance|financière|financier|technique|administrative|administratif|juridique|finanziaria|finanziario|tecnica|tecnico|amministrativa|amministrativo|giuridica|giuridico|vigilanza|intérieur|logistica|migration|numérique|paesaggio|personale|personnel|proprietà|propriété|publiques|recherche|sanitaire|sanitario|sicurezza|trasporti|éducation|affaires|ambiente|armement|aviation|cadastre|commerce|digitale|economia|esercito|finances|gioventù|jeunesse|logement|pubblica|publique|registre|registro|sociales|sviluppo|sécurité|économie|catasto|confini|cultura|culture|douanes|défense|energia|finanze|foreste|interni|justice|paysage|polizia|ricerca|sociale|sociali|travail|égalité|énergie|affari|civile|difesa|dogana|dogane|douane|emploi|esteri|forêts|lavoro|natura|nature|police|routes|sanità|strade|acque|armée|santé|sport|eaux))){1,4})
```

## ORG_BEHOERDE_AMT

```yaml
tag: ORG
stage: 2
pattern: (?<!Ges)\b[A-ZÄÖÜ][a-zäöüß-]{5,}(?:amt|behörde|behoerde|dienste)\b|\b(?:Gemeinde|Stadt|Kantons|Bundes|Steuer|Finanz|Zivilstands)verwaltung\b|\b(?:Einwohnergemeinde|Einwohnerdienste|Gemeindeverwaltung|Staatskanzlei|Regionalgericht|Bezirksgericht|Kreisbüro|Sozialdienst)\b|\bAmt[
  \t]+für[ \t]+[A-ZÄÖÜ][a-zäöüß]{3,}|\b[A-ZÄÖÜ][a-zäöüß]{2,}-[ \t]*und[
  \t]+[A-ZÄÖÜ][a-zäöüß]{3,}(?:behörde|amt|dienste)\b|(?:Ufficio|Sezione|Dipartimento|Servizio|Registro|Controllo|Settore)[
  \t]+(?:(?:dello|della|delle|degli|dei|del)[ \t]+[A-ZÄÖÜÀ-Þa-zàéèìòù'’-]{2,}|(?:di|d'|[a-zàéèìòù'’-]{4,}))(?:[
  \t]+(?:dello|della|delle|degli|dei|del|di|e|approvvigionamento|pianificazione|assicurazioni|comunicazione|comunicazioni|contribuzioni|cooperazione|agricoltura|costruzioni|informatica|innovazione|istituzioni|medicamenti|misurazione|popolazione|veterinario|abitazioni|alimentare|educazione|formazione|metrologia|migrazione|patrimonio|protezione|statistica|territorio|topografia|armamenti|aviazione|commercio|giustizia|gestion|gestione|contrôle|controllo|surveillance|financière|financier|technique|administrative|administratif|juridique|finanziaria|finanziario|tecnica|tecnico|amministrativa|amministrativo|giuridica|giuridico|vigilanza|logistica|paesaggio|personale|proprietà|sanitario|sicurezza|trasporti|ambiente|digitale|economia|esercito|gioventù|pubblica|registro|sviluppo|catasto|confini|cultura|energia|finanze|foreste|interni|polizia|ricerca|sociale|sociali|affari|civile|difesa|dogana|dogane|esteri|lavoro|natura|sanità|strade|acque|sport)){0,2}(?<![
  \t]di)(?<![ \t]da)(?:[ \t]+e[ \t]+[a-zàéèìòù'’-]{2,})?|\b(?:Civil Registry
  Office|Debt Enforcement Office|Land Registry|Residents.? Registration|Tax
  Administration|Federal Chancellery)\b|(?:Amministrazione|Servizio|Ufficio)[
  \t]+(?:comunale|sociale|cantonale)\b|(?:Service|Office|Registre)[ \t]+(?:social|communal|foncier)\b|(?:Office|Service|Contrôle|Registre|Administration|Chancellerie|Autorité)[
  \t]+(?:de|des|du|d'|foncier|communale|cantonale)(?:[ \t]+[a-zàéèêôûç'’-]{2,}){0,3}(?<![
  \t]de)(?<![ \t]du)(?<![ \t]à)(?:[ \t]+et[ \t]+(?:[a-zàéèêôûç'’-]{2,}[
  \t]+){0,2}[a-zàéèêôûç'’-]{2,})?
```

## ORG_BEHOERDE_KANTON

```yaml
tag: ORG
stage: 2
pattern: (?:Repubblica[ \t]+e[ \t]+Cantone|République[ \t]+et[ \t]+Canton(?:[
  \t]+de)?|Republik[ \t]+und[ \t]+Kanton|Staat[ \t]+und[ \t]+Kanton)[
  \t]+(?:St\.[ \t]+Gallen|[A-ZÄÖÜÀ-Þ][A-Za-zäöüà-ÿ'’/-]{2,}(?:[ \t]+[A-ZÄÖÜÀ-Þ][A-Za-zäöüà-ÿ'’/-]{2,})?)
```

## ORG_BEHOERDE_DEPARTEMENT

```yaml
tag: ORG
stage: 2
pattern: (?:Eidgenössisches[ \t]+)?[A-ZÄÖÜ][A-Za-zäöüß]{2,40}(?:-\s*und[
  \t]+[A-ZÄÖÜ]?[A-Za-zäöüß]{2,40})?departement\b(?:[ \t]+[A-ZÄÖÜ]{2,6}\b)?
```

## MARITALSTATUS_KATALOG

```yaml
tag: MARITALSTATUS
stage: 2
pattern: (?i)(?:lié\ par\ un\ partenariat\ enregistré|in\ eingetragener\
  Partnerschaft|in\ unione\ domestica\ registrata|in\ a\ registered\ partnership|aufgelöste\
  Partnerschaft|unione\ domestica\ sciolta|separato\ giudizialmente|dissolved\
  partnership|séparé\ judiciairement|gerichtlich\ getrennt|freiwillig\
  getrennt|partenariat\ dissous|unverheiratet|non\ coniugato|verheiratet|célibataire|non\
  mariée|geschieden|divorziata|divorziato|non\ marié|verwitwet|coniugato|coniugata|divorced|divorcée|divorcé|widowed|married|nubile|celibe|mariée|vedova|single|vedovo|marié|ledig|veuve|veuf)
anchor:
  required: true
  words:
  - Zivilstand
  - état civil
  - etat civil
  - stato civile
  - marital status
  - Personenstand
anchor_same_line: true
anchor_max_distance: 3
```

## RELIGION_KATALOG

```yaml
tag: RELIGION
stage: 2
pattern: (?i)(?:Evangelisch\-Reformierte\ Kirche|jüdische\ Glaubensgemeinschaft|sans\
  appartenance\ religieuse|Chiesa\ evangelica\ riformata|Église\ évangélique\
  réformée|Römisch\-katholische\ Kirche|israelitische\ Gemeinschaft|Église\
  catholique\ romaine|no\ religious\ affiliation|Christkatholische\ Kirche|Chiesa\
  cattolica\ romana|evangelisch\-reformiert|catholique\ chrétienne|comunità\
  israelitica|communauté\ israélite|évangélique\ réformée|evangelica\
  riformata|Protestant\ Reformed|cattolica\ cristiana|catholique\ romaine|Christian\
  Catholic|römisch\-katholisch|senza\ confessione|christkatholisch|cattolica\
  romana|Jewish\ community|sans\ confession|ohne\ Konfession|Roman\ Catholic|protestantisch|konfessionslos|altkatholisch|protestante)
anchor:
  required: true
  words:
  - Konfession
  - Konfessionszugehörigkeit
  - Religion
  - confession
  - appartenance religieuse
  - confessione
  - religione
  - religious affiliation
anchor_same_line: true
anchor_max_distance: 3
```

## SEX_KATALOG

```yaml
tag: SEX
stage: 2
pattern: (?i)(?:femminile|masculin|männlich|weiblich|maschile|féminin|female|male)
anchor:
  required: true
  words:
  - Geschlecht
  - sexe
  - sesso
  - sex
  - gender
anchor_same_line: true
anchor_max_distance: 3
```

## RESIDENCE_STATUS_KATALOG

```yaml
tag: RESIDENCE_STATUS
stage: 2
pattern: (?i)(?:domicilio\ principale|résidence\ secondaire|residenza\
  principale|résidence\ principale|domicilio\ secondario|domicile\ secondaire|permanent\
  residence|temporary\ residence|secondary\ residence|domicile\ principal|Wochenaufenthalt|niedergelassen|main\
  residence|Niederlassung|Hauptwohnsitz|établissement|Nebenwohnsitz|Aufenthalt|domicilio|séjour|dimora)
anchor:
  required: true
  words:
  - Meldeverhältnis
  - Meldeverhaeltnis
  - Wohnsitzart
  - rapport d'annonce
  - type de domicile
  - rapporto di notifica
  - tipo di domicilio
anchor_same_line: true
anchor_max_distance: 3
```

## SEX_KURZ

```yaml
tag: SEX
stage: 2
pattern: (?<![A-Za-zÄÖÜäöü])[mwfdMWFD](?![A-Za-zÄÖÜäöü])
anchor:
  required: true
  words:
  - Geschlecht
  - sexe
  - sesso
  - sex
  - gender
anchor_same_line: true
anchor_max_distance: 2
```
