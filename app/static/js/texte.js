/* MASCHERA, Oberflaeche: Die Beschriftungen in vier Sprachen (`I18N`).
 *
 * Die Saetze stehen je Sprache in `texte_de.js`, `texte_fr.js`, `texte_it.js`
 * und `texte_en.js`.
 */

"use strict";

import { I18N_DE } from "./texte_de.js";
import { I18N_FR } from "./texte_fr.js";
import { I18N_IT } from "./texte_it.js";
import { I18N_EN } from "./texte_en.js";

const I18N = { de: I18N_DE, fr: I18N_FR, it: I18N_IT, en: I18N_EN };

export { I18N };
