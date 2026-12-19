# QIDI Q2 im Firmware-Check

[Read in English](Description.md)

**Ein Sensor liefert nur ein Viertel der erwarteten Messwerte, die Bilderkennung startet alle 18 Sekunden neu und die Filamentbox lehnt 45 Grad ab. Was steckt dahinter? Ein Blick in den Drucker zeigt, welche Fehler sich beheben lassen und wo man die Werkseinstellungen besser in Ruhe lässt.**

*Stand 19. Dezember 2026 · Rund 10 Minuten Lesezeit*

Für den aufschlussreichsten Test musste der Drucker keinen Millimeter fahren. Es genügte, den Beschleunigungssensor am stillstehenden Druckkopf gut fünf Sekunden lang auszulesen. Bei den eingestellten 1600 Messungen pro Sekunde hätten dabei rund 8000 Werte zusammenkommen müssen. In der Datei standen 1984.

Wer den Q2 einfach drucken lässt, bemerkt davon womöglich nichts. Selbst die automatische Kalibrierung kann ein Ergebnis liefern. Ob die Messdaten, aus denen sie es berechnet, etwas taugen, steht auf einem anderen Blatt.

Untersucht wurde ein einzelner Q2 mit QIDI Box und dem [Firmware-Paket 01.01.03.04 in der NA-Variante](docs/baseline.md). Die Änderungen erfolgten nach und nach am selben Gerät. Die Befunde reichen von einem nachmessbaren Programmfehler bis zur Frage, wie viel Platz man Protokolldateien zugestehen möchte. Wer seinen Q2 überprüfen will, kann sich die für ihn interessanten Punkte einzeln vornehmen.

## Warum der Druckkopf zu selten zu Wort kam

Unter der Haube arbeiten mehrere Rechner. Ein kleiner Linux-Rechner führt QIDIs Variante der Druckersteuerung Klipper aus. Eigene Mikrocontroller sitzen unter anderem auf dem Mainboard und am Druckkopf. Für die Bedienung im Browser kommt Fluidd hinzu. Die Schnittstelle Moonraker liefert Fluidd die Daten aus Klipper. Diese Aufteilung erklärt, warum sich manche Probleme mit einer Textdatei beheben lassen und andere einen Eingriff in die Firmware eines Mikrocontrollers erfordern.

Der Beschleunigungssensor LIS2DW am Druckkopf hilft Klipper, Schwingungen zu erfassen. Sie können sich nach einem abrupten Richtungswechsel als abklingendes Wellenmuster neben einer Kante im Druckteil verewigen. Beim sogenannten *Input Shaping* verteilt die Steuerung Bewegungsimpulse zeitlich so, dass sie die störenden Schwingungen möglichst wenig anregen. Welche Filter dafür infrage kommen, ermittelt Klipper bei einer Messfahrt.

Schon beim Abholen der Messwerte ging etwas schief. Der Sensor legt sie in einem kleinen Zwischenspeicher ab. Die Firmware des Druckkopfs wertete die Zahl der wartenden Einträge verkehrt herum aus. Ausgerechnet dann, wenn noch Daten vorlagen, hielt die Abfrageroutine den Speicher für leer.

Kevin O’Connor hat den [Fehler in Klipper korrigiert](https://github.com/Klipper3d/klipper/commit/6269dda56bb7c08263153b18715d08e2d964bcab). Für den Q2 gibt es einen [Patch von rayaanatif](https://github.com/rayaanatif/qidi-q2-accelerometer-fix). Auf dem Testgerät mit der Druckkopf-Firmware 02.02.01.08 ergab die Wiederholungsmessung nach dem Einspielen ein deutlich anderes Bild.

| Messung am ruhenden Druckkopf | Ab Werk | Nach der Korrektur |
|---|---:|---:|
| Dauer | 5,097 s | 5,223 s |
| Messwerte | 1984 | 8349 |
| Messwerte pro Sekunde | 389,08 | 1598,35 |

Die [Rohdaten samt Auswertung](evidence/accelerometer/README.md) erlauben es, die Rechnung nachzuvollziehen. Zwischen dem ersten und dem letzten von 1984 Messpunkten liegen 1983 Zeitabstände. Teilt man deren Anzahl durch die verstrichene Zeit, erhält man die mittlere Abtastrate.

Auch die anschließende Kalibrierung mit `SHAPER_CALIBRATE` lieferte andere Filterempfehlungen. Für die X-Achse änderte sich die vorgeschlagene Frequenz von 68,8 auf 94,4 Hz, für Y von 42,2 auf 50,8 Hz. An der Mechanik hatte sich dabei nichts geändert. **Der Faktor 4,1 beschreibt die gestiegene Abtastrate.** Wie viel davon am gedruckten Teil zu sehen ist, müsste ein Vergleich unter gleichen Bedingungen zeigen. Die Filterwerte dieses Q2 gehören deshalb auch nicht ungeprüft auf einen anderen Drucker.

[Messbericht F01](docs/01-accelerometer.md) · [Eingriff am Druckkopf und Grenzen der Wiederherstellung](patches/toolhead/README.md)

## 6000 statt 20.000?

Der Slicer kann dem Drucker für Außenwände eine andere Beschleunigung vorgeben als für Leerfahrten. Dazu dient der G-Code-Befehl `M204`. QIDIs Makro rechnet mit einem gemeinsamen Wert oder mit einem vollständigen Wertepaar. Liefert der Slicer nur einen der beiden Einzelwerte, greift das Makro auf eine Variable zu, der es zuvor keinen Wert zugewiesen hat.

Die [Korrektur F08](docs/08-m204.md) steckt in einer separat eingebundenen Datei. Sie übernimmt nach einer [Idee von pavver](docs/references.md) auch einen einzelnen P- oder T-Wert. Das ist eine bewusste Abweichung vom regulären Klipper, das solche Einzelangaben ignoriert. Bei zwei Werten gewinnt der kleinere. Aus `M204 P3000 T5000` wurden am Testgerät wie gewünscht 3000 mm/s².

Davon unabhängig ließ sich ausprobieren, was eine niedrigere Obergrenze bewirkt. Die neue Kalibrierung hatte für X und Y rund 6400 und 7600 mm/s² nahegelegt. Mit versuchsweise eingestellten 6000 mm/s² begrenzte das Makro auch eine Anforderung von 10.000 auf 6000. Direkte Steuerbefehle können das Makro allerdings umgehen.

Ein später gedruckter Voron-Würfel sah nach Einschätzung des Anwenders schlechter aus als der erste nach der Toolhead-Korrektur. Die vorhandene Druckdatei fordert 320-mal 10.000 mm/s² an; das neue Makro begrenzt diese Anforderungen auf 6000. Ob die betroffenen Bewegungen Material extrudieren oder Leerfahrten sind, ist noch offen. Auch die Kühlhardware hat sich zwischenzeitlich geändert. Ein ursächlicher Zusammenhang ist nicht belegt. [Details zur Nachuntersuchung](docs/08-m204.md#follow-up-print-observation)

Die Konsolentests fanden bei stehenden Motoren statt. Wer wissen will, wie viel Druckzeit der niedrigere Wert kostet und ob die Kanten sauberer werden, braucht noch zwei vergleichbare Drucke. Für die Reparatur des Makros kann man die bisherige Beschleunigung beibehalten.

### Noch einmal messen statt auf Verdacht zurückbauen

Am 18. Dezember haben wir die Resonanzen erneut gemessen. Die Abtastrate lag in sechs stationären Aufnahmen weiterhin bei etwa 1598 Hz. Zeitweise war das Rauschen auf X erhöht; eine eindeutige Ursache ließ sich nicht ermitteln. Zwei unabhängig aufgenommene X-Spektren zeigen ihr Maximum bei 51,5 Hz, Y bei 49,9 Hz. Auf dem Testgerät blieben schließlich MZV mit 52,8 Hz für X und 50,0 Hz für Y aktiv – auch nach einem Neustart. Die Beschleunigungsgrenze blieb bei 6000 mm/s².

Die drei wiedergefundenen Voron-Würfel unterscheiden sich nach Einschätzung des Anwenders nur geringfügig. Eine leichte Rille vor und nach dem Logo bleibt sichtbar. Ein Beweis dafür, dass F13 oder der alte Input Shaper dafür verantwortlich war, ist das nicht. Die [Messungen und Grenzen des Vergleichs](evidence/recalibration/README.md) sind separat dokumentiert. Die Frequenzen gelten nur für das vermessene Gerät.

## Neun Messpunkte für einen Würfel

Vor dem Druck tastet der Q2 das Bett ab. Aus den Höhenwerten entsteht eine Karte, das *Bed Mesh*. Damit kann die Steuerung beim Druck der ersten Schicht kleine Unebenheiten ausgleichen. Für einen Würfel mitten auf dem Bett fuhr die untersuchte Werkseinstellung selbst im adaptiven Betrieb mindestens 24 Punkte an und nutzte in Y-Richtung die volle Strecke.

Klippers eingebaute adaptive Messung kam bei zwei mittig platzierten Testobjekten mit je neun Punkten aus. Beide Drucke gelangen. 62,5 Prozent weniger Messpunkte bedeuten allerdings noch keine entsprechende Zeitersparnis beim Druckstart.

Der Haken liegt am vorderen Bettrand. Dort zieht die Düse je nach Startablauf eine Linie, um den Materialfluss in Gang zu bringen. Ein eng um den Würfel gelegtes Messfeld erfasst diese Linie womöglich gar nicht. Wer nur das Bauteil in der Slicer-Vorschau kontrolliert, übersieht leicht, was der Drucker vor der ersten Schicht macht. **Bei unklarer Startsequenz ist das größere Messfeld die bessere Wahl.**

Nach einem der Versuche forderte Fluidd zum Speichern und Neustarten auf. Ein Vergleich mit der Konfigurationsdatei zeigte, dass sämtliche Höhenwerte bereits auf dem Datenträger standen. QIDIs Speicherfunktion schreibt die Datei ohne Neustart und ließ dabei die interne Liste ausstehender Änderungen unverändert. Der experimentelle Patch entfernt nach erfolgreichem Speichern gezielt den betreffenden Eintrag. Andere ungespeicherte Änderungen bleiben sichtbar. Die Offline-Tests gelangen, der Nachweis beim nächsten Druck steht aus. Ob der unveränderte Werksablauf denselben Anzeigefehler auslöst, ist offen.

[Adaptives Messfeld F04](docs/04-adaptive-mesh.md) · [Speicherstatus F05](docs/05-save-config.md)

### Wenn die Messung wiederholt werden muss

Auch bei der einzelnen Höhenmessung steckt ein Fehler im Python-Code. Überschreiten die Messwerte die erlaubte Streuung, setzt die Originalroutine den Wiederholungszähler bereits beim ersten Wiederholungsversuch wieder auf null. Die eingestellte Obergrenze greift dadurch bei fortlaufend verworfenen Messungen nicht. Außerdem nullt sie den Sensor noch vor dem Abheben. Die [Korrektur F13](patches/probe/README.md), angeregt durch das Projekt Q2 Tweaked, lässt den Zähler weiterlaufen und verschiebt das Nullsetzen hinter den Rückzug. Die Messparameter bleiben unverändert.

Der Q2 hat danach normal referenziert und gemessen. 20 Messungen an derselben Stelle ergaben eine Spannweite von 11,25 µm bei einer Standardabweichung von rund 2,5 µm. Das spricht für eine gute Wiederholbarkeit in genau diesem Versuch, sagt aber nichts über die absolute Genauigkeit oder einen Gewinn durch die Korrektur aus. Der tatsächlich geänderte Wiederholungsfall wurde in zehn Offline-Tests geprüft, nicht durch einen absichtlich provozierten Messfehler am Drucker. Ein vollständiges Messfeld nach der Änderung steht noch aus. [Messwerte und Einschränkungen](evidence/probe/README.md)

## Die Box sagt gleichzeitig Nein und Ja

Wer in Fluidd die Filamentbox auf 45 °C einstellen wollte, bekam ein rot umrandetes Eingabefeld und den wenig hilfreichen Hinweis „Min or 0“. Die aktuelle Temperatur zeigte die Oberfläche dagegen anstandslos an. Wie konnte sie den Istwert kennen und am Sollwert scheitern?

Beide Angaben nehmen unterschiedliche Wege. Den Messwert liefert der laufende Betrieb. Für die Eingabeprüfung braucht Fluidd zusätzlich die Konfiguration der Heizung. QIDI erzeugt diese beim Start aus den Einstellungen der angeschlossenen Box. Dabei führte die Software für die Box-Heizung eine eigene Liste der gelesenen Einstellungen. In der zentralen Liste, die Moonraker nach außen reicht, fehlten dadurch die Temperaturgrenzen.

Die [erste Korrektur F10](patches/box/README.md#f10) sorgt dafür, dass die Heizung ihre Einstellungen in der gemeinsamen Liste hinterlässt. Einen wichtigen Hinweis dazu lieferte [muchak1994-lpg im QIDI-Fehlerbericht 23](https://github.com/QIDITECH/QIDI_Q2/issues/23). Damit wäre die sichtbare Störung behoben gewesen. Beim Blick in den Code fiel allerdings auf, dass die Steuerung selbst zu großzügig prüfte.

Für die Box waren zwei verschiedene Obergrenzen hinterlegt. Der Temperaturfühler durfte bis 100 °C melden, als Sollwert waren höchstens 90 °C konfiguriert. Dass ein Fühler auch Temperaturen oberhalb des gewünschten Arbeitsbereichs erfassen soll, leuchtet ein. Für die Prüfung eines Heizauftrags taugt diese höhere Grenze aber nicht. Genau sie zog der allgemeine Programmteil heran. Die zusätzliche Sollwertprüfung galt im untersuchten Befehlspfad nur für die Druckkammer.

Im Offline-Test mit den Originaldateien akzeptierte die Software deshalb auch Werte oberhalb der konfigurierten Sollwertgrenze. [F11](patches/box/README.md#f11) prüft bei nummerierten Box-Heizungen beide Bereiche. **Die 90 °C stammen aus der Konfiguration und sind keine Empfehlung zum Trocknen von Filament.** Lehnt die Steuerung eine Eingabe ab, bleibt der vorherige Heizauftrag aktiv. Zum Abschalten dient ausdrücklich die Null.

Beide Korrekturen liefen gemeinsam auf dem Testgerät. Fluidd akzeptierte 40 °C und zeigte 100 % angeforderte Heizleistung an. Auch die Eingabe von null funktionierte. Die Grenzfälle blieben den [zwölf Offline-Tests](patches/box/test_offline.py) vorbehalten. Einen längeren Trocknungslauf oder eine Prüfung sämtlicher Schutzfunktionen ersetzt dieser Versuch nicht.

### Die Box zurück ins Dashboard holen

Obwohl die Filamentseite im mitgelieferten Fluidd fehlt, liefert Moonraker weiterhin Box- und Filamentdaten. F17 nutzt die bereits vorhandenen Vuex-Daten und ergänzt das Dashboard um eine native Karte. Das große JavaScript-Bundle des Herstellers bleibt dabei unverändert. Ein kleiner separater Helfer wird über die HTML-Startdatei geladen.

Version 0.2 stellte die Anzeige wieder her. Version 0.3 ergänzte das manuelle RFID-Lesen, Version 0.4 die Material- und Farbauswahl aus den vier zur jeweiligen Düse gehörenden lokalen Katalogen. Ein Wechsel des Herstellers setzt die Materialauswahl zurück; geschrieben wird erst auf ausdrückliches Speichern. Es gibt keine automatische Wiederholung. Die Oberfläche prüft den Leerlaufzustand und bestätigt Änderungen anhand der vom Drucker gemeldeten Daten.

Ab Version 0.5 kamen Laden und Entladen hinzu. Der Helfer ruft nur die originalen QIDI-Befehle auf; Heizen, Schneiden, Transport und Reinigung steuert weiterhin die Firmware. Beim ersten Test wurde der Abschluss nicht zuverlässig erkannt, obwohl QIDI den Ablauf erfolgreich beendet hatte. Fluidd erhielt bei Zustandsänderungen teilweise nur einzelne Felder des Task-Objekts. Mit 0.5.2 liest der Helfer den vollständigen Status über die lokale Moonraker-Schnittstelle und gibt die Bedienung erst nach bestätigtem Abschluss wieder frei. Der erneute Lade- und Entladezyklus funktionierte nach Angaben des Anwenders ohne Neuladen der Seite. Version 0.5.3 prüft zusätzlich die lokale API, WebSocket-Adresse, aktive Instanz und Verbindungskennung. Bei erkanntem Verbindungswechsel während einer laufenden Anfrage bleibt die Bedienung gesperrt. Bisher nur offline getestet.

Die Anzeige, RFID-Leseoperation und Materialbearbeitung wurden an einem Q2 erprobt. Das Ende eines RFID-Lesevorgangs beweist noch nicht, dass tatsächlich ein Tag erkannt wurde. Die externe Spule, Persistenz nach Materialwechsel und Synchronisation mit dem Touchscreen sind noch nicht vollständig geprüft. Auswerfen (Eject), Fehlerfälle und mehrere Boxen sind für die Bewegungsfunktionen nicht validiert. [F17: Vorschau, Quelltext und Installationsdetails](patches/fluidd/README.md).

### Wenn der Filamentvorschub aussetzt und der Druck weiterläuft

Bei einer vermeintlichen Filamentverhedderung fiel im PAUSE-Makro ein falscher Motorname auf. [F18](patches/pause/README.md) korrigiert nur diesen Namen. Die Offline-Tests waren erfolgreich und die Installation wurde bestätigt, die korrigierte Pause-Sequenz ist am Gerät aber noch nicht geprüft. Bei einem späteren PLA+-Druck setzte der Vorschub ohne automatische Pause aus. Das entnommene Filament war gewellt und zeigte Zahnradabdrücke. Andere Q2-Besitzer berichten ähnliche Störungen. [F19](docs/19-box-sync.md) untersucht deshalb Box, Buffer, mechanischen Widerstand und Hotend-Kühlung getrennt. Ein überwachter XYZ-Würfel aus demselben Box-Slot wurde bei 210 °C und abgenommenem Deckel ohne sichtbaren Vorschubausfall gedruckt. Temperatur und Kühlung wurden nicht getrennt untersucht; die Ursache bleibt offen. Einen F19-Patch gibt es noch nicht.

## Welcher Chip ist eigentlich wie warm?

Die Temperatur des Rechners im Drucker ließ sich mit zwei Konfigurationszeilen in Fluidd sichtbar machen. Linux und Klipper meldeten bei einer Stichprobe übereinstimmend 32,6 °C. Auch der Mikrocontroller am Druckkopf lieferte einen Wert, rund 22,5 °C. Der eignet sich zur Beobachtung des Temperaturverlaufs am Chip. Die Düsentemperatur misst ein anderer Fühler.

Beim Mainboard endete derselbe Versuch mit einem stillgelegten Drucker. Klipper wollte aus zwei Kalibrierwerten eine Steigung berechnen. Beide Werte waren gleich, der Treiber dividierte durch null und brach den Start ab. Das Protokoll verrät weder die Rohwerte noch die Ursache. Für die Diagnose eines defekten Chips reicht das nicht.

Nach dem Zurückspielen der vorherigen Konfiguration startete der Q2 wieder. Die [Vorlage für die Temperaturanzeige](patches/klipper/q2_temperatures.cfg) enthält deshalb nur die beiden funktionierenden Sensoren. Auch die Ansteuerung des Mainboard-Lüfters blieb unverändert. Die Software meldete zwar volle Leistung, eine Drehzahl lieferte sie nicht. Ob eine andere Ansteuerung die Kühlung unter Last verbessert, ist noch offen.

[Temperaturmessungen und Startfehler F09](docs/09-electronics.md)

## Alle 18 Sekunden ein neuer Anlauf

Auf dem Linux-Rechner fiel ein Dienst auf, der in einer einzigen Sitzung 42-mal neu startete. Die Software für die KI-Bilderkennung scheiterte schon beim Laden eines Bestandteils der Rechenbibliothek NumPy. Der Dienstmanager wartete anschließend 15 Sekunden und versuchte es erneut. Einschließlich der Startzeit ergab das etwa alle 18 Sekunden einen Fehlversuch.

Die Anwendung bringt ihre eigene Python-Umgebung mit. In den untersuchten NumPy- und OpenCV-Verzeichnissen fehlten die kompilierten Bibliotheken. Wer einfach das NumPy-Paket von Debian nachinstalliert, erreicht diese private Umgebung womöglich gar nicht. Auf dem Testgerät wurde der defekte Dienst deaktiviert. Damit endeten die Neustarts, die Bilderkennung blieb außer Betrieb. Welche Folgen das für alle Aufnahme- und Zeitrafferfunktionen hat, ist noch zu prüfen.

Ein zweiter Dienst scheiterte bei der Installation eines Grafikpakets. Zuvor hatte das Startskript das Linux-Dateisystem auf synchrones Schreiben umgestellt. Die Markierung für einen abgeschlossenen Erststart fehlte. Das System behielt die synchrone Betriebsart bei.

Nach der Umstellung auf gepufferte Schreibzugriffe konnte Linux Schreibvorgänge zusammenfassen. In zwei jeweils einminütigen Stichproben sank die Zahl der abgeschlossenen Schreibvorgänge von 461 auf 162. Die Last war nicht identisch. Wie oft der Flash-Speicher intern tatsächlich beschrieben wurde, verraten diese Zahlen ohnehin nicht. Bei einem Stromausfall können noch gepufferte Daten verloren gehen. Die Wiederaufnahme eines Drucks nach einem solchen Ausfall wurde mit dieser Änderung nicht erprobt.

Auch beim Aufräumen lohnt ein zweiter Blick. Ein einzelnes Klipper-Tagesprotokoll belegte 91 MiB. Wer dem Linux-Systemjournal nur 64 MiB zugesteht, spart an dieser Datei kein Byte. Klipper schreibt sie separat. Die ebenfalls erprobte Verteilung von Diensten und Hardware-Interrupts auf die vier Prozessorkerne bleibt ein Versuch. Ein Geschwindigkeitsvorteil ist bisher nicht belegt.

[Bilderkennung F02](docs/02-algo-app.md) · [Startskript und Dateisystem F03](docs/03-rockchip.md) · [Linux-Einstellungen F07](docs/07-host-tuning.md)

## Wie ein Piepton zum Verlust der Einstellungen führen kann

Um den Signalton abzuschalten, genügt eine Null. Klipper schreibt dafür die gesamte Variablendatei neu. Darin stehen unter anderem auch Angaben zu den Filamentplätzen der Box. Das Problem entsteht schon beim Öffnen zum Schreiben. In diesem Moment kürzt die ursprüngliche Software die Datei auf null Bytes. Scheitert der nächste Schritt, sind auch die Daten weg, die man gar nicht ändern wollte. Im Offline-Test genügte dazu ein simulierter Schreibfehler.

Die [Korrektur F12](patches/variables/README.md) greift eine Idee aus dem Community-Projekt Q2 Tweaked auf. Klipper schreibt die Daten zunächst in eine temporäre Datei im selben Verzeichnis. Erst wenn deren Inhalt synchronisiert ist, ersetzt sie die bisherige Datei in einem Schritt. Anschließend synchronisiert Klipper das Verzeichnis. Sind die Daten bytegleich, entfällt der Austausch. Eine Sperre schützt zusätzlich vor überlappenden Änderungen innerhalb derselben Klipper-Instanz.

Am Q2 diente der Signalton als Test. Beim Umschalten von null auf eins änderte sich nur die erwartete Zeile. Nach dem Zurücksetzen stimmten alle 1873 Bytes wieder mit der Sicherung überein. Offen bleibt, warum sich beim Dienststart zuvor der Änderungszeitpunkt trotz gleichen Inhalts verschoben hatte. Wie sich der Drucker bei einem echten Stromausfall verhält, wurde nicht getestet.


## Wenn der Z-Offset verloren geht

Beim Druckstart setzt QIDI den G-Code-Z-Offset vorübergehend auf null und lädt erst später den gespeicherten Wert. Bricht man den Druck in diesem Zwischenzustand ab, kann das Speichermakro genau diese Null als dauerhaften Wert übernehmen. Die [Korrektur F15](patches/z-offset/README.md) übernimmt eine Idee aus Q2 Tweaked: Temporäre Einstellungen werden markiert, sodass das Speichermakro sie ignoriert. Eine bewusst eingestellte Null bleibt gültig. Auch beim Sichern und Wiederherstellen des G-Code-Zustands bleibt die Markierung erhalten.

Auf dem Testgerät haben wir die Umschaltung und die Wiederherstellung mit dem bereits vorhandenen Offset von null geprüft, ohne den Druckkopf zu bewegen. 14 Offline-Tests decken auch den eigentlichen Fehlerfall ab. Dass bei einem echten Druckabbruch ein gespeicherter Wert ungleich null erhalten bleibt, ist auf Hardware noch nicht bestätigt.

## Wenn das Log auf Chinesisch wechselt

Einige QIDI-Erweiterungen von Klipper und Moonraker geben in der ansonsten englischen Konsole und im Log chinesische Meldungen aus. Die optionale [Lokalisierung L](patches/localization/README.md) ersetzt ausgewählte Ausgabetexte in zwei Stufen. Der Q2 mit F13 und F15 startete danach erfolgreich und gab die neuen englischen Meldungen aus. Kompilierte Module, Protokollwerte und möglicherweise maschinell ausgewertete Meldungen der Druckwiederaufnahme bleiben unverändert. Das ist eine Komfortänderung, keine Verbesserung der Druckqualität. Ein vollständiger Drucktest nach der Lokalisierung steht noch aus.

## Wie lokal ist der LAN-Modus?

Unmittelbar nach dem Umschalten auf LAN-Betrieb verschwand die beobachtete MQTT-Verbindung zum Hersteller. Wer an dieser Stelle die Untersuchung beendet hätte, wäre mit dem Ergebnis vermutlich zufrieden gewesen. Nach dem Neustart verband sich der Q2 erneut mit `us-mqtt.qidimaker.com` auf Port 8883. Welche Daten dabei übertragen wurden, lässt sich aus dem Verbindungsaufbau allein nicht ableiten.

Wer den Drucker ausschließlich lokal betreiben möchte, kann ausgehende Verbindungen am Router kontrollieren und dort für IPv4 und IPv6 begrenzen. Dabei können Cloud-Funktionen und Updates ausfallen. Am Testgerät wurden außerdem der Netzwerkzugang über die Android Debug Bridge und mehrere ungenutzte Fernzugriffsdienste abgeschaltet. Wer Zugänge einschränkt, sollte vorher prüfen, wie er anschließend noch auf das Gerät kommt.

Ein aus früheren Firmware-Versionen gemeldeter Wechsel der Ethernet-Hardwareadresse ließ sich hier nicht überprüfen. Während der Untersuchung bestand keine Kabelverbindung.

[Netzwerkbefunde F06](docs/06-network.md)

## Was sich am eigenen Q2 lohnt

Die ergiebigsten ersten Schritte verändern am Drucker gar nichts. Eine kurze Sensoraufzeichnung zeigt, ob die Abtastrate zum eingestellten Wert passt. Der Neustartzähler der Bilderkennung verrät, ob sich ein Blick ins Fehlerprotokoll lohnt. Und wer dem LAN-Modus auf den Grund gehen will, schaut nach dem nächsten Neustart noch einmal in die Verbindungsliste seines Routers.

Für den Eingriff am Druckkopf liegt die Hürde deutlich höher. Eine passende Versionsnummer allein genügt dafür nicht. Auf dem Testgerät wurden die geänderte Anwendung und der unveränderte Bootloader nach dem Schreiben zurückgelesen. Eine vollständige Rückkehr zum Werkszustand wurde bisher nicht durchgespielt. Wer keine geprüfte Sicherung außerhalb des Druckers und keinen belastbaren Rückweg hat, sollte beim Messen bleiben.

Das Projekt stellt [einzelne Korrekturen und Versuche](patches/README.md) mit unterschiedlichen Risiken bereit. Vor jeder Änderung sollte man die [Gerätedaten](docs/baseline.md) mit dem eigenen Drucker vergleichen und den [Stand der Erprobung](docs/validation.md) nachlesen. Änderungen nur am kalten, stillstehenden Drucker vornehmen. Nach einem Firmware-Update muss man erneut prüfen, welche Fehler noch vorliegen und welche eigenen Anpassungen das Update überschrieben hat.

Wer sich von ChatGPT, Claude oder einem anderen Assistenten begleiten lassen möchte, kann ihm den Link zum Projekt und folgenden Auftrag geben.

> Lies zuerst die [AGENTS.md](AGENTS.md). Hilf mir auf Deutsch, meinen QIDI Q2 zu überprüfen. Erkläre mir jeweils einen Schritt und warte auf meine Ausgabe. Lies zunächst nur den Zustand aus. Sag mir, welche Befunde zu meinem Gerät passen und was noch unklar ist. Frag mich vor jeder Änderung.

Die [Quellen und Vorarbeiten aus der Community](docs/references.md) sowie die [Messdaten](evidence/README.md) sind öffentlich. Das Projekt ist unabhängig von QIDI.
