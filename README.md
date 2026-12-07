# Alles zusammen: Lager, Lkw und Zug am selben Kran – Streamlit-Demo

**Stand:** Die Demo ist lokal gebaut; das Repository `github.com/sebastianhanisch-net/kai-gesamt-demo` ist angelegt (öffentlich, 2026-12-07), die App ist noch nicht deployt (daher kein Link auf eine Live-Demo).

Achtes Stück der Reihe zum Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](https://sebastianhanisch-kai-entkopplung-demo.streamlit.app/),
[Zählen oder rechnen](https://sebastianhanisch-kai-zuteilung-demo.streamlit.app/), [Vorab auslagern](https://sebastianhanisch-kai-vorab-demo.streamlit.app/),
[Freiheit in der Ladefolge](https://sebastianhanisch-kai-ladefolge-demo.streamlit.app/), [Schiff oder Lkw](https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app/),
[Das Gedächtnis des Lagers](https://sebastianhanisch-kai-lager-demo.streamlit.app/) und [Der Zug kommt](https://sebastianhanisch-kai-zug-demo.streamlit.app/). Die Lkw (Stück 5), das Lager mit Gedächtnis (Stück 6, Umstapeln) und der Zug mit Frist (Stück 7)
sind jedes für sich untersucht. Hier stehen **alle drei am selben Stapelkran wie das Schiff**. Die Demo fragt: **Addieren sich die Verluste von Lager und Zug? Verlieren die Lkw im Lager Zeit durch das Umstapeln? Hält der Zug seine Frist,
wenn auch das Lager umstapelt? Und bleibt die Rangfolge der Bahnregeln?**

**Alle Werte der Anlage, des Lagers und des Zuges sind angenommen. Das Modell ist nicht validiert; nichts davon ist an einem Terminal gemessen.** Die Zahlen zeigen, wie sich dieses Modell verhält. **Eine der vorab festgelegten Aussagen (G2, „Lkw verlieren im Lager
Zeit durch das Umstapeln“) ist verfehlt** und steht unten und auf der Seite so, nicht umgedeutet.

## Abgrenzung zu anderen Demos des Portfolios

Hier steht alles zusammen an einem Kran; die Einzelstücke stehen in den Nachbardemos.

* [`kai-schiff-lkw-demo`](https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app/) (Stück 5): Lkw am Stapelkran, ohne Lager mit Gedächtnis und ohne Zug.
* [`kai-lager-demo`](https://sebastianhanisch-kai-lager-demo.streamlit.app/) (Stück 6): Das Lager mit Gedächtnis (Umstapeln), ohne Lkw und ohne Zug.
* [`kai-zug-demo`](https://sebastianhanisch-kai-zug-demo.streamlit.app/) (Stück 7): Der Zug mit Frist und die Bahnregeln, ohne Lager mit Gedächtnis.

## Warum dieses Problem

Jedes der drei Stücke hat seinen Preis einzeln gemessen. Am wirklichen Kran fallen sie zusammen: Die Lkw nehmen ihre Container aus demselben Stapel wie das Schiff und stapeln dafür um, und der Zug mit seiner Frist stellt sich mit seinen Zubringern am selben Landplatz an.
Wenn sich die Verluste nicht einfach addieren, genügt es nicht, die Einzelzahlen zu summieren. Die Demo macht sichtbar, was Lager, Lkw und Zug im Modell gegenüber dem Bezug R0 an Umschlag verlieren, und prüft, ob die Aussagen der Einzelstücke (die Frist hält unter B2, die Rangfolge der Bahnregeln) mit dem Lager auf den Zufalls-Seeds dieser Demo bestehen bleiben.

## Befunde und Korrekturen gegenüber der Vormessung

Vor dem Bau lagen eine Vormessung (30 Zufalls-Seeds 10000 bis 10029) und eine Bestätigung mit festgelegten Aussagen und Schwellen. Die Demo hat alles mit den Zufalls-Seeds 11000 bis 11049 neu gerechnet; die Zahlen unten sind nur die dieser Rechnung.
**Erfüllt** haben G1 (die Verluste von Lager und Zug addieren sich nicht; die Richtung stand vorab nicht fest), G3 (B2 hält die Frist von 3 Stunden auch mit Lager: auf diesen 50 Zufalls-Seeds in 900 von 900 Zügen je Betrieb), G4 (in den 4 800 Läufen kein Stillstand, kein verlorener Zug, mit Auftragsfenster W = 4) und
G5 (Rangfolge B1 < B3 < B2 im Verlust des Schiffs). **Nicht erfüllt** hat G2: Die Kranwartezeit der Lkw steigt im Löschen nur um +4,4 bis +5,4 % und bleibt damit in 0 von 6 Einstellungen über der Schwelle von 10 %; die Aussage gilt bei dieser Schwelle nur für das Laden (im Löschen ist der Anstieg klein, 3,9 bis 6,8 Standardfehler über null, aber unter der Schwelle) und wird nicht umgedeutet.
Dazu kommen ein Teil von G1 (die Richtung ist je Betrieb verschieden, die Erklärung nicht geprüft), die Spanne von B3 mit Lager (ohne Schwelle berichtet) und der Fall „nur Lager“, der keinen reinen Lagerverlust zeigt. Das steht auch auf der Seite, damit sie nicht nur die bestandenen Aussagen zeigt.
Aus der Bestätigung (4 800 Läufe auf denselben Zufalls-Seeds) übernimmt die Demo die Entscheidung.

| Erwartung | Messung | Aussage |
|---|---|---|
| Lkw verlieren im Lager Zeit durch das Umstapeln: Ihre Kranwartezeit steigt gegen den Bezug um mindestens 10 % (und 2 Standardfehler) in mindestens 5 von 6 Einstellungen, im Laden und im Löschen. | **Verfehlt.** Laden +58,4 bis +66,2 % (6 von 6 Einstellungen), Löschen nur +4,4 bis +5,4 % (0 von 6; klein, aber 3,9 bis 6,8 Standardfehler über null). Warum, ist nicht gemessen. | G2 |
| Die Verluste addieren sich nicht (die Richtung stand nicht fest). | Erfüllt, aber mit entgegengesetztem Vorzeichen: Laden W = −6,7 bis −5,2 Pp (weniger als die Summe), Löschen W = +1,7 bis +2,3 Pp (mehr als die Summe); die Erklärung ist nicht geprüft. | G1 |
| Auch B3 hält die Frist mit Lager (berichtet, ohne Schwelle). | B3 mit Lager hält 67 bis 80 % (Laden) und 55 bis 93 % (Löschen) der Züge; B3 ohne Lager wurde in diesem Raster nicht gemessen. | G3 (B3) |
| Der Fall „nur Lager“ (Lo) zeigt den Lagerverlust allein. | Nein: V(Lo) liegt im Löschen bei −7,8 Pp von U₀ (negativ in 6 von 6 Einstellungen), weil der Bezug R0 Lkw hat und Lo keine; der Lagerverlust mit Lkw ist V(L) (28,5 Pp im Laden, 2,5 Pp im Löschen). | V(Lo) |

## Modell

Die Seeseite ist die der ersten Stücke mit deren Standardwerten: drei Brücken mit je 500 Containern, ein gemeinsamer Pool von Fahrzeugen (drei oder sechs je Brücke), sechs Blöcke mit je einem Stapelkran und vier **Landplätzen**, die sich die Lkw und der Zug teilen,
Laden oder Löschen, drei Bauarten (ATT mit Übergaberahmen, ATT ohne Rahmen, Straddle Carrier). Beim Laden hat eine Brücke höchstens 4 Container voraus bestellt (Auftragsfenster W = 4, fest). Die Lkw kommen bei Last* (Laden 4, Löschen 2 je Stunde und Block) und werden nach der festen Landregel „älteste zuerst“ bedient.

**Das Lager:** Jeder Block hat 40 × 10 = 400 Stapel mit höchstens vier Lagen. Der Anfangsfüllgrad ist fest (Laden 0,5, Löschen 0,3). Holt ein Auftrag (Schiff, Lkw oder Zubringer) einen Container, so wählt er gleichverteilt unter den belegten Plätzen des Blocks, nicht klug; bringt er einen Container (das Schiff beim Löschen, Lkw und Zubringer bei der Anlieferung), wählt er gleichverteilt unter den Stapeln mit freiem Platz;
die Zahl der Container über dem gewählten ist die Zahl der Umstapelungen, jede Umstapelung ist Kranzeit, und das Ziel ist der nächste freie Stapel. Ein Auftrag kennt seinen Container nicht, ein Bestandsbuch gibt es nicht.

**Der Zug:** Er kommt zu den Stunden 2, 6 und 10 und bringt 54 Container auf zwei benachbarte Blöcke. Jeder Container ist mit der Wahrscheinlichkeit 0,5 eine Abholung (vom Lager auf den Zug), sonst eine Anlieferung. Der **Zubringer** k kommt zur Zeit Ankunft + Fahrt (4 Minuten) + k · Spiel (120 Sekunden),
stellt sich an den Landplätzen des Blocks an (gemeinsame Schlange mit den Lkw) und bekommt bei der Platzvergabe einen Kranauftrag der dritten Klasse; er nimmt seinen Container wie ein Lkw aus dem wirklichen Stapelzustand. Die **Zugdauer** reicht von der Ankunft des Zuges bis zur Abfahrt des letzten Zubringers vom Landplatz;
die **Frist** (3 Stunden) ist gehalten, wenn die Zugdauer sie nicht überschreitet.

**Die Bahnregel** ordnet die wählbaren Aufträge am Stapelkran eines Blocks: **B1** („See vor Bahn“) nimmt die Bahn nur, wenn kein Schiffsauftrag wählbar ist, **B2** („Bahn vor allem“) gibt der Bahn absoluten Vorrang, und **B3** verhält sich wie B1, bis ein wählbarer Zubringer zu einem Zug gehört, der älter ist als Frist minus Reserve (90 Minuten); dann wie B2.
Unterbrochen wird nie. Ohne Lager ist der Lauf in den geprüften Fällen bitgleich dem des Bahn-Bausteins (Stück 7), ohne Zug und Lkw dem des Lager-Bausteins (Stück 6) und ohne alles dem des Kerns; geprüft sind Mini-Instanzen im Test (`tests/test_kern_gesamt.py`, `tests/test_auswertung.py`) und vor dem Bau 1 500 Konfigurationen je Abschaltung, keine abweichend.

**Fälle** (Lkw, Bahnregel, Lager): R0 (Lkw, kein Zug, kein Lager) ist der **Bezug**; Lo („nur Lager“: keine Lkw, kein Zug, mit Lager), L (Lkw, kein Zug, mit Lager), Z (Lkw, B2, ohne Lager), G1, G2 und G3 (Lkw, mit Lager, Bahnregel B1, B2 und B3) und G2o (G2 ohne Lkw).

**Hauptmaß:** Umschlag je Brückenstunde = 500 Container geteilt durch die Stunden, bis die letzte Brücke fertig ist. Der **Verlust** V ist der Umschlag gegen den Bezug R0 mit demselben Zufalls-Seed, in Prozent des Umschlags von R0; Differenzen von Verlusten stehen in Prozentpunkten (Pp) von U₀ (dem Umschlag im Bezug). Wo diese Demo von „kostet“ spricht, meint sie den Verlust gegen R0 bei gleichem Zufalls-Seed, keine Aussage über die Ursache.
Die Wechselwirkung ist W = V(G2) − (V(L) + V(Z)), gepaart über die Zufalls-Seeds.

## Methodik

12 Einstellungen (2 Betriebe × 3 Bauarten × 3 und 6 Fahrzeuge je Brücke) × 8 Fälle = 96 Zellen, je 50 Zufalls-Seeds (11000 bis 11049), zusammen 4 800 Läufe (96 × 50) in `precomputed.json`. Die Vergleiche sind **gepaart**: Alle Fälle einer Einstellung bekommen dieselben Zufalls-Seeds, also
dieselben Dauern der Brücke, dieselben Zufallszahlen von Lager und Lkw und dieselben Container des Zuges. „Deutlich“ heißt: mindestens 10 % bzw. 1 Pp und mindestens 2 Standardfehler (G2 und G1); die Schwellen der Aussagen sind die der Vormessung: G1 mindestens 1 Pp und 2 Standardfehler in mindestens 4 von 6 Einstellungen je Betrieb,
G2 mindestens 10 % und 2 Standardfehler in mindestens 5 von 6, G3 B2 mit Lager hält mindestens 90 % der Fristen, G5 V(G1) < V(G3) < V(G2) in mindestens 5 von 6. Jeder der 4 800 Läufe wurde mit Protokoll gerechnet und vom Protokollprüfer mit den Sätzen von Lager, Landseite und Zug geprüft (0 Funde);
ein eigener Zähler prüft die Wahl des Krans bei jeder Entscheidung gegen die Bahnregel (0 Funde). Die Vorrechnung dauerte beim Bau 330 Sekunden mit 10 Prozessen; ein Einzellauf live rechnet auf diesem Rechner etwa 0,4 Sekunden.
Für jede Reglerstellung außerhalb der 12 Einstellungen oder der 8 Fälle rechnet die Seite den einen Lauf live, ohne Mittel aus der Vorrechnung.

## Befunde (gemessen, keine Behauptungen)

Die Zahlen sind Mittel über 50 Zufalls-Seeds im Modell (viele zusätzlich Mittel über die sechs Einstellungen, wo es dasteht), außer den Zählungen („n von 6 Einstellungen“), den Spannen, den längsten beobachteten Werten und den ausdrücklich genannten Nebenmessungen. Welche Zahl in welchem Test steht, zeigt die Tabelle „Zahl und Test“ im Abschnitt „Tests“; was dort fehlt, ist als „Messung dieser README, nicht im Test“ gekennzeichnet.

| Frage | Befund | Voraussetzung |
|---|---|---|
| Was kostet das Lager mit Lkw? (G2) | Das Lager kostet das Schiff bei vorhandenen Lkw: Der Verlust von „Lager mit Lkw“ (L) gegen den Bezug R0 (Lkw, kein Lager, kein Zug, derselbe Zufalls-Seed) beträgt im Mittel der sechs Einstellungen im Laden 28,5 Pp von U₀ (Spanne 28,0 bis 28,9) und im Löschen 2,5 Pp (2,3 bis 2,8); „kostet“ heißt hier nur dieser Verlust bei gleichem Zufalls-Seed, keine Aussage über die Ursache. Die Lkw nehmen ihre Container aus dem wirklichen Stapelzustand: Je Auslagerung gibt es im Laden 0,85 Umstapelungen beim Schiff und 0,86 beim Lkw, im Löschen 0,71 beim Lkw (das Schiff löscht ohne Umstapeln); eine Umstapelung kostet 66 bis 69 s Kranzeit. **G2 ist verfehlt:** Die Kranwartezeit der Lkw steigt gegen den Bezug im Laden um +58,4 bis +66,2 % (6 von 6 Einstellungen mit mindestens 10 % und 2 Standardfehlern; jede Differenz mindestens 39,6 Standardfehler), im Löschen nur um +4,4 bis +5,4 % (0 von 6). „Lkw verlieren im Lager durch das Umstapeln Zeit“ gilt in diesen Messungen nur für das Laden, bei der Schwelle von 10 %; im Löschen ist der Anstieg klein (3,9 bis 6,8 Standardfehler über null), aber unter der Schwelle. | Last\*, Spiel 120 s, Frist 3 Stunden, W = 4; Fall L gegen den Bezug R0 (nur Lkw), gepaart über die Zufalls-Seeds; alle drei Bauarten, 3 und 6 Fahrzeuge je Brücke |
| Und der Zug? Wie viel kostet das Lager, wenn er dabei ist? | Der Zug (B2, mit Lkw, ohne Lager) kostet das Schiff im Mittel der sechs Einstellungen im Laden 15,6 Pp von U₀ (Spanne 14,6 bis 16,3) und im Löschen 19,0 Pp (15,9 bis 20,3), jeweils als Verlust gegen R0 bei gleichem Zufalls-Seed. Kommt das Lager dazu (G2), ist der Verlust gegen R0 im Laden 38,0 Pp (37,3 bis 38,4) und im Löschen 23,5 Pp (20,6 bis 24,7): das Lager kostet bei schon vorhandenem Zug im Laden +22,4 und im Löschen +4,5 Pp, der Zug bei schon vorhandenem Lager im Laden +9,4 und im Löschen +21,0 Pp. Die Frist von 3 Stunden hält der Zug unter B2 ohne Lager in 100 % (Laden) und 100 % (Löschen) der Züge und mit Lager in 100 % und 100 %; die mittlere Zugdauer liegt ohne Lager bei 2,01 h und mit Lager bei 2,28 h (Laden), im Löschen bei 1,92 h und 1,99 h. Die Kranarbeit eines Zuges je Block ändert sich durch das Lager um +12,3 bis +12,8 min (Laden) und +11,2 bis +11,5 min (Löschen). | Wie oben; Zug unter B2 mit Lkw, ohne und mit Lager |
| Addieren sich die Verluste? (G1) | Die Verluste addieren sich nicht, und die Richtung hängt vom Betrieb ab. **Laden:** V(L) + V(Z) = 28,5 + 15,6 = 44,1 Pp (Mittel der sechs Einstellungen), gemeinsam (G2) 38,0 Pp, also **weniger** als die Summe (W = −6,7 bis −5,2 Pp je Einstellung, 6 von 6 Einstellungen mit mindestens 1 Pp und 2 Standardfehlern; gemeinsam 0,86 der Summe). **Löschen:** 2,5 + 19,0 = 21,5 Pp, gemeinsam 23,5 Pp, also **mehr** als die Summe (W = +1,7 bis +2,3 Pp, 6 von 6; gemeinsam 1,09 der Summe). Die Richtung ist gemessen; warum sie vom Betrieb abhängt, ist nicht geprüft. | Wie oben; W = V(G2) − (V(L) + V(Z)), gepaart |
| Hält der Zug die Frist, wenn das Lager umstapelt? (G3) | B2 (Bahn vor allem) hält die Frist von 3 Stunden auch mit Lager: in 100 % der Züge im Laden und in 100 % im Löschen (6 von 6 bzw. 6 von 6 Einstellungen mindestens 90 %; je Betrieb 900 Züge auf den 50 Zufalls-Seeds der Demo); die längste Zugdauer eines Laufs liegt im Mittel über die Zufalls-Seeds höchstens bei 2,52 h (Laden) und 2,10 h (Löschen), die längste beobachtete bei 2,98 h und 2,73 h. In der Vormessung auf 30 anderen Zufalls-Seeds (10000 bis 10029) hielt 1 von 1 080 Zügen die Frist nicht (3,13 h; nicht in precomputed.json und nicht im Test). Die Aussage gilt für 54 Container auf 2 Blöcken, Spiel 120 s, Frist 3 Stunden und feste Füllgrade. Die Zugarbeit je Block ändert sich durch das Lager um +12 bis +13 min (Laden) und +11 bis +12 min (Löschen). **B3** (Vorrang erst, wenn der Zug dringend wird) hält mit Lager nur 67 bis 80 % (Laden) und 55 bis 93 % (Löschen) der Züge (6 von 6 bzw. 5 von 6 Einstellungen unter 90 %); B3 ohne Lager ist in diesem Raster nicht gemessen, ein Vergleich steht aus. **B1** (See vor Bahn) hält mit Lager höchstens 1,3 %. G3 lautet auf diesen 50 Zufalls-Seeds: hält weiter. | Frist 3 Stunden; B3 ohne Lager nicht gemessen |
| Welche Bahnregel zahlt wer? (G5) | Die Rangfolge der Bahnregeln bleibt mit Lager: Das Schiff verliert unter B1 am wenigsten, unter B3 mehr und unter B2 am meisten (Mittel der sechs Einstellungen: Laden 30,6 / 35,9 / 38,0 Pp, Löschen 2,9 / 20,7 / 23,5 Pp von U₀ unter B1 / B3 / B2; V(G1) < V(G3) < V(G2) in 6 von 6 bzw. 6 von 6 Einstellungen). Die Wartezeit am Kran (Schiff, Lkw, Zubringer; verschieden gerechnet: Schiff ab Bereitschaft, Lkw ab Landplatz ohne die Wartezeit davor, Zubringer ab Ankunft einschließlich der Wartezeit vor dem Landplatz, jeweils bis zum Kranbeginn) beträgt im Laden unter B1 298 / 361 / 4 353 s und unter B2 336 / 396 / 450 s, im Löschen unter B1 353 / 472 / 10 927 s und unter B2 412 / 565 / 162 s (Mittel der sechs Einstellungen). | Wie oben; Mittel der sechs Einstellungen |
| Hängt es an den Lkw? (V(Lo)) | Die Lkw kosten das Schiff bei vorhandenem Lager mit Zug im Laden +15,5 Pp (G2 gegen G2o: 38,0 gegen 22,5 Pp von U₀) und im Löschen +8,5 Pp (23,5 gegen 15,0 Pp); die mittlere Zugdauer ist ohne Lkw im Lager kürzer (Laden 1,93 h gegen 2,28 h, Löschen 1,91 h gegen 1,99 h; G2o gegen G2), die Frist halten beide in 100 % bzw. 100 % (G2o: 100 % bzw. 100 %). Ohne Zug kosten sie bei vorhandenem Lager (L gegen Lo) im Laden +18,6 und im Löschen +10,3 Pp; ob sie ohne Lager ähnlich viel kosten, ist nicht gemessen. **Hinweis zum Bezug:** V ist gegen R0 gerechnet, und R0 hat Lkw, „nur Lager“ (Lo) hat keine. Darum ist V(Lo) im Löschen negativ (−7,8 Pp von U₀, in 6 von 6 Einstellungen unter null), und V(Lo) ist nicht der Lagerverlust allein; der Lagerverlust mit Lkw ist V(L). Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen. | Wie oben; G2o ist G2 ohne Lkw, Lo ist das Lager ohne Lkw und ohne Zug |
| Kein Stillstand (G4) und was insgesamt erfüllt ist | Erfüllt (nach den Schwellen der Vormessung): G1 Die Verluste von Lager und Zug addieren sich nicht, je nach Betrieb in verschiedener Richtung; G3 B2 hält die Frist von 3 Stunden auch mit Lager (auf den 50 Zufalls-Seeds der Demo); G4 In den 4 800 Läufen kein Stillstand, kein verlorener Zug (Fenster W = 4); G5 Die Rangfolge der Bahnregeln bleibt: B1 < B3 < B2 im Verlust des Schiffs. **Nicht erfüllt: G2 Lkw verlieren im Lager Zeit durch das Umstapeln (bei der Schwelle von 10 % nur beim Laden).** G0 (bitgleiche Abschaltungen) ist eine Messung vor dem Bau (1 500 Konfigurationen je Abschaltung, keine abweichend; nicht in precomputed.json und nicht im Test). | Mit Auftragsfenster W = 4 |

## Ehrliche Grenzen

| Was das Modell annimmt oder weglässt | Was daraus folgt |
|---|---|
| **Ein Schiffsanlauf, kein Terminal über eine Woche.** „Alles zusammen“ heißt Schiff, Lkw, Zug und das Lager an den Blöcken dieses einen Anlaufs | Kein Lager über Tage (Liegezeiten, Auslagern zwischen den Schiffen), kein Bahnkran als Server, keine Gleise, keine Verspätungen. Der Fahrplan hat einen Zug alle 4 Stunden, jeder auf seinem eigenen Paar von Blöcken; unter B1 dauern die Züge im Mittel länger als 4 Stunden und überlappen sich (Stichprobe: 10 von 10 nachgerechneten Läufen je Betrieb, ATT mit Übergaberahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 11000 bis 11009; nicht in der Demo gerechnet), mehrere Züge am selben Block gibt es nicht. Die Zahlen sagen nichts über eine Woche Betrieb. |
| **Kein Bestandsbuch:** Seeseite, Lkw und Zubringer wählen bei der Auslagerung gleichverteilt unter den belegten Plätzen des Blocks, bei der Einlagerung gleichverteilt unter den Stapeln mit freiem Platz, nicht klug | Ein Auftrag kennt seinen Container nicht; Liegezeiten und Stapelreihenfolge sind nicht modelliert. Die Umstapelungen (0,86 je Auslagerung im Laden, 0,71 im Löschen für Lkw) gelten für diese blinde Wahl, nicht für eine kluge Stapelung. |
| **Alle Annahmen ohne Beleg:** Anfangsfüllgrad φ₀ fest (0,5 beim Laden, 0,3 beim Löschen), Lkw bei Last*, 54 Container je Zug auf 2 Blöcken, Fahrplan (Stunde 2, 6, 10), Fahrt 4 min, Spiel 120 s, Frist 3 Stunden, Reserve 90 min | Nur diese Werte wurden gemessen; ein anderer Füllgrad kann die Größe der Wechselwirkung ändern; ob sich dabei das Vorzeichen ändert, ist nicht gemessen (mit Lager, Lkw und Zug unter B2 steigt der Füllgrad im Lauf im Mittel der sechs Einstellungen beim Löschen von 0,30 auf 0,46 und fällt beim Laden von 0,50 auf 0,34). |
| **G2 ist verfehlt und steht so da:** Die Kranwartezeit der Lkw steigt im Lager nur beim Laden über die Schwelle von 10 % | Die Kranwartezeit der Lkw steigt im Laden um +58,4 bis +66,2 %, im Löschen nur um +4,4 bis +5,4 % (Schwelle 10 %, 0 von 6 Einstellungen; im Löschen ist der Anstieg klein, aber 3,9 bis 6,8 Standardfehler über null); „Lkw verlieren im Lager durch Umstapeln Zeit“ gilt bei der Schwelle von 10 % nur für das Laden. |
| **V(Lo) ist beim Löschen negativ, weil der Bezug R0 Lkw hat und Lo nicht** | Der Fall „nur Lager“ ist kein reiner Lagerverlust (V(Lo) im Löschen −7,8 Pp von U₀); der Lagerverlust mit Lkw ist V(L). Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen. |
| **Die Richtung von G1 ist gemessen, ihre Erklärung nicht geprüft.** B3 mit Lager wurde nicht gegen B3 ohne Lager gemessen; die Landregel ist fest („älteste zuerst“), das Auftragsfenster W = 4 ist Voraussetzung | Ohne Fenster endeten in der Suche vor dem Bau (nicht in precomputed.json und nicht im Test) 691 von 2 592 Läufen mit Lager und Zug mit „die vorab gezogenen Ankünfte reichen nicht“, keiner verklemmte; mit Fenster verklemmte keiner der 2 592 Läufe. Derselbe Fehler trat ohne Fenster auch ohne Lager und Zug auf (52 von 216 Läufen) und nur beim Laden. B3 hält mit Lager nur in 0 von 6 (Laden) und 1 von 6 (Löschen) Einstellungen mindestens 90 % der Fristen. |
| **Keine Verklemmung in den Läufen der Demo gefunden, bewiesen ist nichts; nicht validiert.** Der Anschluss eigener Verfahren (Stück 8b) ist nicht gebaut | In den vorgerechneten 4 800 Läufen kam keine vor (längster Lauf 40,0 h), ebenso nicht in der Suche mit Fenster 4 (2 592 Läufe). In der Zufallsprüfung der Zweitumsetzung mit beliebigen Parametern (6 012 Läufe) verklemmten 207, in beiden Umsetzungen gleich (nicht in precomputed.json und nicht im Test). Bestätigt ist nur die Reproduzierbarkeit auf anderen Zufalls-Seeds, nicht die Wirklichkeit. |

**Nicht validiert.** Keine Betriebsdaten; die Zahlen zeigen, wie sich dieses Modell verhält, nicht was ein bestimmter Terminal leistet.

## Verifikation

* **Abschaltungen bitgleich in den geprüften Fällen:** Ohne Lager entsteht derselbe Lauf wie im Bahn-Baustein, ohne Zug und Lkw wie im Lager-Baustein, ohne alles wie im Kern (Mini-Instanz-Tests `tests/test_kern_gesamt.py` und `tests/test_auswertung.py`). Eine größere Prüfung vor dem Bau
  (1 500 Konfigurationen je Abschaltung, keine abweichend; nicht in `precomputed.json` und nicht im Test) steht in den Berichten der Reihe; sie ist eine Stichprobe, kein Beweis.
* **Orakel** (`tests/test_oracle_kai_gesamt.py`): eigene Formeln für die Umstapeldauer, die Wahl unter den belegten Plätzen, die Umstapelungen je Auslagerung und den Umschlag aus den Sätzen; Gegenproben verändern den Baustein absichtlich (eine Millisekunde mehr Umstapelzeit, Gleichstand beim Ziel,
  flach auf den höchsten Stapel, „kostenlos“ wird erkannt, nur der oberste Container) und müssen vom Orakel bemerkt werden.
* **Protokollprüfer:** ohne Befund in jedem der 4 800 vorgerechneten Läufe (`test_g4_kein_stillstand`) und im verkürzten Lauf der Draufsicht (`tests/test_draufsicht.py`).
* **Kontrolle gegen die Rohdaten:** Die Bestätigungsmessung vor dem Bau hat dieselben 4 800 Läufe gerechnet (mit eigenen Messskripten, nicht mit den Dateien dieser Demo). `tests/test_kontrolle_zahlen.py` vergleicht sie Lauf für Lauf mit `precomputed.json` (Unterschied höchstens 1e-9)
  und rechnet G1 bis G5 aus den Rohdaten mit eigenem Code neu; die Rohdaten liegen nicht in diesem Repo, ohne sie wird übersprungen.
* **Draufsicht:** Sie ist die Kern-Vorlage, zur Laufzeit um das Lager (Stapelhöhen, Umstapeln), die Landplätze mit Lkw und Zubringern ergänzt (`ges_szene.py`); `tk_szene.py` und `tk_draufsicht.html` bleiben unverändert. Das Zeichenskript wird mit Node abgespielt (ohne Node übersprungen).
* **Zweite Umsetzung und Verklemmungssuche:** Der Baustein „Gesamt“ wurde vor dem Bau von einer zweiten, nur nach der Beschreibung gebauten Umsetzung nachgerechnet (6 012 Läufe, keiner wich ab; 207 davon verklemmten, in beiden Umsetzungen gleich) und gezielt auf Verklemmungen abgesucht
  (Ergebnisberichte außerhalb dieses Repos; die Tests wiederholen die Rechnungen nicht, `test_zweitumsetzung_und_abschaltungen_stehen_in_den_berichten` prüft nur, dass die Berichte diese Zahlen nennen). Beide Umsetzungen sind KI-gestützt entstanden, vom selben Modell: unabhängig im Vorgehen, nicht im Urheber.
* **Noch nicht gelaufen:** der Test unter Linux (Docker), `/demo-check` und eine Prüfung der Aussagen durch einen Menschen; die Demo ist unter Windows geprüft.
* **Gelaufen:** eine unabhängige Aussagenprüfung (ein eigener Durchgang gegen Code und `precomputed.json`, Neurechnung der 4 800 Läufe gleich der Vorrechnung): 48 Aussagen, davon 29 belegt, 16 mit Einschränkung, 1 übertrieben und 2 nicht prüfbar; kein Fehler im Code gefunden, die Texte sind danach eingeschränkt worden.
* **Oberfläche:** AppTest (Knöpfe, Auswahlen, Adresszeile, Vergleich, Presets), Layout, Urteils-Texte als reine Funktionen.

## Tests

**472 Tests** (`pytest tests/`): Orakel, Auswertung, vorgerechnete Werte, Urteile, Kontrolle gegen die Rohdaten, Seite (AppTest), Layout, Presets, Fußzeile, Draufsicht, Kernkopie (Prüfsummen, `tests/kern_pruefsummen.json`) und die Kerntests. Die Läufe der Seite rechnen live.
Die Aussagen dieser README und der Seite sind in `tests/test_claims.py` und `tests/test_verdicts.py` festgehalten, aber nicht jede einzelne Zahl: Die Tabelle nennt, welcher Test welche Zahl oder Aussage prüft, und welche Zahlen nur aus einer Messung stammen, die dieses Repo nicht wiederholt.
„Geprüft“ heißt hier: Die Zahl steht in `precomputed.json` (oder folgt daraus) und der Test rechnet sie mit eigenem Code neu und vergleicht sie mit dem Text; bei den Texten der Seite vergleicht er die Seite im AppTest.

| Zahl oder Aussage | Test |
|---|---|
| Raster: 12 Einstellungen × 8 Fälle × 50 Zufalls-Seeds = 4 800 Läufe | `test_raster` |
| Anlage: 3 Brücken, 6 Blöcke, 500 Container, 4 Landplätze, Auftragsfenster W = 4, 400 Stapel mit vier Lagen; Zug: Fahrplan, 54 Container, 2 Blöcke, Fahrt, Spiel, Frist, Reserve; Last*, Anfangsfüllgrad | `test_anlage_und_feste_werte` |
| G2: Verlust von L, Umstapelungen je Auslagerung, Anstieg der Kranwartezeit der Lkw, kleinste Zahl der Standardfehler | `test_lager_lkw_und_g2` |
| Der Zug mit und ohne Lager: Verluste, Frist, Zugdauer, Kranarbeit | `test_zug_und_lager_dazu` |
| G1: V(L) + V(Z), V(G2), W je Einstellung, Verhältnis zur Summe (0,86 und 1,09) | `test_g1_addieren_sich_nicht` |
| G3: gehaltene Fristen mit Lager (B2, B3, B1), größte Zugdauer, Zugarbeit | `test_g3_b2_haelt_die_frist_mit_lager` |
| G5: Rangfolge der Bahnregeln, Wartezeiten am Kran | `test_g5_rangfolge` |
| G2o, Lo und V(Lo) im Löschen (negativ, −7,8 Pp) | `test_lkw_haengt_und_v_lo` |
| G4: kein Stillstand, längster Lauf, 9 000 Züge mit 486 000 Zubringern | `test_g4_kein_stillstand` |
| Tabelle „Alle Einstellungen“ der Seite | `test_alle_einstellungen` |
| Die Tabellen „Ehrliche Grenzen“ und „verfehlte Erwartungen“ stehen wortgleich in README und Seite | `test_grenzen_stehen_wort_fuer_wort_auf_seite_und_in_readme`, `test_verfehlte_erwartungen_stehen_auf_seite_und_in_readme` |
| Die Texte der Befunde dieser README sind die der Seite | `test_befunde_der_readme_sind_die_texte_der_seite` |
| G2 steht als verfehlt da und wird nirgends umgedeutet | `test_g2_wird_als_verfehlt_ausgewiesen_und_nicht_umgedeutet` |
| Gepaarte Zufallszahlen, Protokollprüfer, Zweitumsetzung | `test_aussagen_ueber_den_zufall_gepaart_und_pruefer` |
| 6 012 Läufe der Zweitumsetzung (davon 207 verklemmt), 1 500 Konfigurationen je Abschaltung, 2 592 Läufe der Suche nach Verklemmung | `test_zweitumsetzung_und_abschaltungen_stehen_in_den_berichten` (nur mit den Berichten neben dem Demo-Ordner, sonst übersprungen) |
| Jeder der 4 800 Läufe gleich den Rohdaten der Bestätigung; G1 bis G5 aus den Rohdaten neu gerechnet | `tests/test_kontrolle_zahlen.py` (alle Tests, ohne die Rohdaten übersprungen) |
| Eigene Formeln der Umstapeldauer, Wahl der Container, Gegenproben | `tests/test_oracle_kai_gesamt.py` (alle Tests) |
| Die README nennt das Repository ohne Link und keine Live-Adresse dieser Demo (Repository angelegt, App noch nicht deployt) | `test_readme_nennt_das_repository_ohne_link_und_ohne_live_adresse` |
| Die README behauptet nichts über Prüfungen, die nicht gelaufen sind | `test_readme_behauptet_nichts_ueber_nicht_gelaufene_pruefungen` |
| Abgrenzung zu den Nachbardemos | `test_abgrenzung_nennt_die_nachbarn` |
| Der Hinweis im PDF-Bericht nennt Lager, Lkw und Zug | `test_pdf_hinweis_nennt_lager_lkw_und_zug` |
| Diese Tabelle nennt nur vorhandene Tests | `test_tabelle_zahl_und_test_nennt_nur_vorhandene_tests` |
| Vorrechnung 330 s mit 10 Prozessen; ein Einzellauf live etwa 0,4 s; die Nebenmessungen vor dem Bau (1 500 Konfigurationen je Abschaltung, 691 von 2 592 Läufen ohne Fenster, 52 von 216 Läufen ohne Fenster ohne Lager und Zug, 1 von 1 080 Zügen der Vormessung ohne gehaltene Frist, 96 Prüfläufe mit Mutationsprobe) | Messung dieser README, nicht im Test (die Nebenmessungen stehen als Konstanten im Code und tragen den Hinweis „nicht in precomputed.json und nicht im Test“) |

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `ges_constants.py` | Regler, Raster, Fälle, Werte von Lager und Zug, Presets, Farben |
| `ges_evaluation.py` | Einzellauf, Kennzahlen, vorgerechnete Werte, Zahlenformate |
| `ges_urteile.py` | Die Aussagen G1 bis G5, die Urteils-Texte der Seite, die Tabellen der Grenzen und der verfehlten Erwartungen |
| `ges_visualization.py` | Plotly-Abbildungen |
| `ges_presets.py` | Permalink, Schnellstart, Zufalls-Seed |
| `ges_szene.py` | Draufsicht mit Lager, Landplätzen, Lkw und Zubringern: Ergänzung der Kern-Vorlage |
| `ges_pdf_export.py`, `ges_layout.py` | PDF-Bericht, fester Kopf |
| `ts_gesamt.py`, `ts_gesamt_maass.py`, `ts_gesamt_pruefer.py` | Der Baustein „Gesamt“ (Unterklasse des Bahn-Bausteins) mit Kennzahlen und Protokollprüfer |
| `ts_bahn.py`, `ts_bahn_maass.py`, `ts_bahn_pruefer.py` | Der Baustein des Zuges |
| `ts_lager.py`, `ts_lager_maass.py`, `ts_lager_pruefer.py` | Der Baustein des Lagers (Umstapeln) |
| `ts_land.py`, `ts_land_maass.py`, `ts_land_pruefer.py` | Der Land-Baustein (Lkw, Landplätze, Landregel) |
| `ts_takt.py`, `ts_sim.py` | Ereignisschleife (SimPy) und Abläufe |
| `tk_zufall.py`, `tk_anlage.py`, `tk_regeln.py` | Zufall, Anlage und Containerdaten, Schnittstelle der Regeln |
| `tk_protokoll.py`, `tk_masse.py`, `tk_pruefer.py` | Ablaufprotokoll, Maße, Prüfer |
| `tk_szene.py`, `tk_draufsicht.html` | Draufsicht: Protokoll → Zeitleisten, Zeichnen im Browser |
| `modul_frisch.py` | Neu laden nach einem Update |
| `precomputed.json`, `generate_precomputed.py` | Vorgerechnete Läufe (96 Zellen × 50 Zufalls-Seeds) |
| `tools/kern_abgleich.py` | Kopie des Kerns mit der Quelle vergleichen (nur dort, wo die Quelle liegt) |
| `tests/` | siehe Tests |

Die `tk_`- und `ts_`-Dateien und die `test_kern_*`-Tests sind unveränderte Kopien aus der gemeinsamen Quelle der Reihe (`tests/test_kern_kopie.py`).

## Bewusst nicht umgesetzt

Ein Bestandsbuch (kluge Wahl der Container), Liegezeiten und Lager über Tage, ein Bahnkran als eigener Server, Gleise und Rangieren, Verspätungen, mehrere Züge am selben Block (der Fahrplan hat einen Zug alle 4 Stunden, jeder auf seinem eigenen Paar von Blöcken), eine andere Landregel als „älteste zuerst“, B3 ohne Lager im selben Raster, ein anderer Anfangsfüllgrad als 0,5 (Laden)
und 0,3 (Löschen), ein Auftragsfenster größer als 4, eine andere Reserve von B3 als 90 Minuten, der Anschluss eigener Verfahren (Stück 8b), mehrere Annahmen zugleich ändern.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Werte neu vorrechnen (gemessen beim Bau: 330 s mit 10 Prozessen, hängt vom Rechner ab): `python generate_precomputed.py 10`.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, SimPy, NumPy, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
