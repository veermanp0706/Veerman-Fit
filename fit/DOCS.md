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
- **Vandaag:** de training van vandaag, je stappen tegenover je stappendoel, gewicht en vet, slaap en rusthartslag, en per dag van deze week of je getraind en je stappendoel gehaald hebt. Tik op **Start training**.
- **Training:** het programma en de niveaus, met je laatste trainingen. Tik op een niveau om te wisselen.
- **Inzicht:** gewicht en vetpercentage, stappen, slaap en rusthartslag (week, maand, jaar of alles), je consistentie en de beste set per oefening.
- **Instellingen** (tandwiel rechtsboven): niveau, rusttijd, stappendoel, herinnering en Apple Gezondheid.

Na 5 trainingen op rij waarin je alle doelen haalt, stelt de app het volgende niveau voor. Je beslist zelf of je overstapt.

## Apple Gezondheid

### Sensoren uit de Companion-app
1. In de Home Assistant-app op je iPhone: zet de Apple Gezondheid-sensoren aan (Companion App, onder Labs) die je wilt gebruiken: gewicht, vetpercentage, stappen, afstand, verdiepingen, slaap en rusthartslag.
2. In Fit: **Instellingen → Sensoren uit de Companion-app**. Fit herkent de sensoren meestal zelf; pas ze zo nodig aan.

Fit leest de sensoren elke 5 minuten uit. Gewicht en vet bewaart Fit per meting; van stappen, afstand en verdiepingen de hoogste stand van de dag; van slaap en rusthartslag de laatste waarde van de dag. De sensoren geven alleen hun huidige waarde, dus de grafieken vullen zich vanaf de dag dat je ze koppelt. Bij het opstarten en na het kiezen van een sensor haalt Fit ook de historie van de laatste 10 dagen uit Home Assistant op, zodat er niets gemist wordt als de add-on even uit stond.

## Meldingen
De herinnering gaat via de Home Assistant Companion-app (`notify.mobile_app_*`). Kies het apparaat in Instellingen en stuur een testmelding om te controleren of het werkt. Je krijgt alleen een melding als je die dag nog niet getraind hebt.

## Stokfiguren en video's
Elke oefening heeft een geanimeerde stokfiguur. Die worden gegenereerd met `python3 tools/figures_gen.py`. Met `tools/figures_sheet.py` maak je een contactsheet om ze te controleren.

Een MP4 in `app/static/media/<oefening>.mp4` (bijvoorbeeld `pushups.mp4`) vervangt de stokfiguur van die oefening.

## Metingen controleren
In **Instellingen → Metingen** zie je je metingen van de laatste 30 dagen. Je kunt een foute meting verbergen. Een sensorwaarde die sterk afwijkt (meer dan 25%) wordt als "afwijkend" gemarkeerd en telt pas mee nadat je hem goedkeurt.

## Opties
- **`demo`:** gebruikt een aparte database met nepgegevens. Je echte data blijft onaangeroerd.
