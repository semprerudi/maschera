/* MASCHERA, Oberflaeche: der Einstieg.
 *
 * Die anderen Teile brauchen einander im Kreis, und dann entscheidet der
 * Browser, welcher zuerst laeuft. Diesen hier importiert keiner: er kommt
 * sicher nach allen anderen, und erst dann darf `start()` laufen.
 */

"use strict";

import { start } from "./start.js";

start();
