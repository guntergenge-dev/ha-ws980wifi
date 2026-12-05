# ELV WS980WiFi für Home Assistant

Liest die Wetterstation ELV WS980WiFi direkt im lokalen Netz aus (TCP, Port 45000). Kein Cloud-Konto und keine CCU nötig.

## Installation über den Marketplace

1. Marketplace öffnen, oben rechts ⋮ → **Benutzerdefinierte Repositorys**.
2. Die Adresse dieses Repositorys eintragen, Typ **Integration**, hinzufügen.
3. „ELV WS980WiFi“ herunterladen und Home Assistant neu starten.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → ELV WS980WiFi**, IP-Adresse der Station eingeben.

## Sensoren

Innen- und Außentemperatur, Taupunkt, Windchill, Hitzeindex, Luftfeuchte innen/außen, Luftdruck absolut/relativ, Windrichtung, Windgeschwindigkeit, Windböe, Regenrate, Regen heute/Woche/Monat/Jahr/gesamt, Helligkeit, UV-Strahlung, UV-Index.

## Verhalten

- Abfrage jede Minute, ohne Home Assistant zu blockieren.
- Antworten mit falscher Prüfsumme werden verworfen. Nach drei Fehlversuchen werden die Sensoren „nicht verfügbar“, bis wieder gültige Daten kommen.
- 0 mm Regen bzw. 0 lx werden als 0 angezeigt, nicht als „unbekannt“.
- Die Adresse lässt sich später über **Neu konfigurieren** ändern.

Datenformat nach dem WS980-Protokoll, wie es auch [eXtgmA/ws980wifi](https://github.com/eXtgmA/ws980wifi) nutzt; der Code ist neu geschrieben.
