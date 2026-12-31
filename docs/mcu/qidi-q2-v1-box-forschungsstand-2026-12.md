# QIDI Q2 V1 USB Box: Firmware, RFID und 4-zu-1-Hub

## Firmware der V1 USB Box

Untersucht wurde die Firmware `02.03.01.13` der V1 USB Box. Die Box-MCU liest konfigurierte Eingänge ein, meldet ihren Zustand an den Klipper-Host und führt dessen Motorbefehle aus. Der Host verwaltet die Zuordnung der Filamentslots und den Ablauf beim Laden und Entladen. Dadurch lässt sich ein gemeldeter Eingangspegel getrennt vom gespeicherten Zustand eines Slots untersuchen.

Der bisherige Offline-Bericht vergleicht 129 benannte Funktionen mit einem Klipper-Referenzbuild. Das entspricht laut Bericht etwa 63 Prozent der Codefläche. Er ordnet die Funktionen wie folgt ein:

| Ergebnis des Vergleichs | Funktionen |
| --- | ---: |
| Bytegleich | 65 |
| Unterschiede in Konstanten | 31 |
| Unterschiedlicher Maschinencode, als funktional gleichwertig bewertet | 24 |
| Unterschiede im Verhalten oder bei der Initialisierung | 9 |

Die spätere statische Nachprüfung setzte bei den Einstiegsadressen ausgewählter Funktionen an. Sie präzisierte deren Grenzen und bestätigte unter anderem, dass die Firmware beim Einrichten bestimmter Eingänge direkt eine erste Statusmeldung erzeugt. Wie der Host diese Meldung verarbeitet und welcher Pegel bei einem konkreten Entladevorgang tatsächlich anliegt, sind eigene Prüffragen. Die 209 gemeldeten bestandenen Tests beziehen sich auf die gesamte MCU-Emulationssuite. Eine unabhängige Wiederholung der vollständigen Suite steht aus.

## RFID-Modul für den Klipper-Host

Im experimentellen RFID-Modul wertet der Rust-Kern die Tag-Daten aus und verwaltet den Lesevorgang. Der Python-Adapter bindet den Kern an Klipper an und steuert die Abfragen und Timer. Die Offline-Regression vom 27. Dezember prüfte Fehler bei der Erstanfrage und bei späteren Abfragen. Dabei wurde jeweils auch geprüft, ob währenddessen eine neue Lesung für denselben oder einen anderen Slot begonnen hat. Der Adapter räumt nach einem Fehler die betroffene Lesung samt Timer auf. Eine zwischenzeitlich gestartete Lesung läuft weiter.

Der Bericht dokumentiert 16 bestandene Adaptertests und 19 bestandene Blackbox-Tests mit simulierten Antworten. Ein separates synthetisches Referenzmodell prüfte außerdem, wie sich ein Materialvorschlag an die jeweilige Slotbelegung binden lässt. Eine Entnahme verwirft den Vorschlag. Die Übernahme erfordert eine Bestätigung. Zwei übereinstimmende Antworten allein können im Modell die Herkunft der Daten von der aktuell eingelegten Spule nicht belegen. Eine Freigabe für den Druckbetrieb steht aus.

## Vorbereitung der Hub-Messung

Der Hub-Anschluss hat laut Sichtprüfung fünf Positionen, von denen vier belegt sind. Die Fotos deuten auf ein Steckerraster von etwa 2,0 mm hin. Die Gehäuseform ähnelt JST PH. Das Raster wurde am eigenen Hub noch nicht nachgemessen. Beschriftungen auf einem Platinenfoto geben einen Anhaltspunkt für Versorgung, Masse und zwei getrennte Signale. Welche Kontakte diese Funktionen am untersuchten Hub haben, ist offen.

Das ossziloskop ist für die Messung vorbereitet. Für den Messadapter ist ein zweites Original-Hubkabel in der Q2-Ausführung vorgesehen. Am Hub selbst wurde noch nicht gemessen. Versorgungsspannung, Pinbelegung und Signalverlauf sind deshalb weiterhin offen.
