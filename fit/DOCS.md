# Fit

## Oefeningen en afwisseling
De app kiest elke dag 6 oefeningen uit een bibliotheek van 58 oefeningen zonder hulpmiddelen:
- **Dagtypes:** ze rouleren in de volgorde A → B → C → A → B → D.
  - A = duwen en core
  - B = benen en conditie
  - C = rug, core en stabiliteit
  - D = een vaste militaire drill, 2 rondes
- **Moeilijkheid:** je niveau (1–6) bepaalt welke moeilijkheid meedoet en hoe hoog de doelen zijn.
- **Geen herhaling:** oefeningen uit je laatste twee trainingen worden overgeslagen.
- **Wisselen:** past een oefening even niet, tik dan op ⇄ (Training) of op **Wissel** (tijdens de training).

## Gebruik
- **Vandaag:** je streak, je weekdoel en de training van vandaag. Tik op **Start training**.
- **Training:** het programma en de niveaus, met je laatste trainingen. Tik op een niveau om te wisselen.
- **Inzicht:** gewicht en vetpercentage (maand, jaar of alles), je consistentie en de beste set per oefening.
- **Instellingen** (tandwiel op Vandaag): niveau, rusttijd, herinnering en Apple Gezondheid.

Na 5 trainingen op rij waarin je alle doelen haalt, stelt de app het volgende niveau voor. Je beslist zelf of je overstapt.

## Apple Gezondheid

### Historie (eenmalig)
1. Op de iPhone: open **Gezondheid**, tik op je profielfoto en kies **Exporteer alle gezondheidsgegevens**.
2. Bewaar de zip in Bestanden.
3. In Fit: ga naar **Instellingen → Historie importeren** en kies de zip.

Ingelezen worden gewicht, vetpercentage en voedingswaarden (energie, eiwit, koolhydraten, vet). Dubbele metingen slaat de app over, dus opnieuw importeren kan altijd.

### Nieuwe metingen: sensoren uit de Companion-app
1. In de Home Assistant-app op je iPhone: zet de Apple Gezondheid-sensoren aan (Companion App, onder Labs).
2. In Fit: **Instellingen → Sensoren uit de Companion-app**. Gewicht en vetpercentage worden automatisch herkend; pas ze zo nodig aan.

Fit leest de sensoren elke 5 minuten uit en bewaart elke nieuwe meting. Bij het opstarten en na het kiezen van een sensor haalt Fit ook de historie van de laatste 10 dagen uit Home Assistant op, zodat er niets gemist wordt als de add-on even uit stond.

## Meldingen
De herinnering gaat via de Home Assistant Companion-app (`notify.mobile_app_*`). Kies het apparaat in Instellingen en stuur een testmelding om te controleren of het werkt. Je krijgt alleen een melding als je die dag nog niet getraind hebt.

## Stokfiguren en video's
Elke oefening heeft een geanimeerde stokfiguur. Die worden gegenereerd met `python3 tools/figures_gen.py`. Met `tools/figures_sheet.py` maak je een contactsheet om ze te controleren.

Een MP4 in `app/static/media/<oefening>.mp4` (bijvoorbeeld `pushups.mp4`) vervangt de stokfiguur van die oefening.

## Metingen controleren
In **Instellingen → Metingen** zie je je metingen van de laatste 30 dagen. Je kunt een foute meting verbergen. Een sensorwaarde die sterk afwijkt (meer dan 25%) wordt als "afwijkend" gemarkeerd en telt pas mee nadat je hem goedkeurt.

## Opties
- **`demo`:** gebruikt een aparte database met nepgegevens. Je echte data blijft onaangeroerd.
