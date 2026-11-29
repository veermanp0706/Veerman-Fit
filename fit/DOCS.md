# Fit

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

### Dagelijkse sync met een iOS-opdracht
Het endpoint is `POST http://<tailscale-ip>:8100/api/gezondheid`.

Stuur het token mee als header `Authorization: Bearer <token>`. Het token staat in Instellingen.

De opdracht stuurt per type één verzoek met JSON:
```json
{
  "type": "gewicht",
  "values": "84,2\n84,0",
  "dates": "2026-11-29T07:02:13+01:00\n2026-11-28T07:05:00+01:00"
}
```
- **`type`:** `gewicht`, `vet`, `energie`, `eiwit`, `koolhydraten` of `vetten`. De Engelse namen werken ook.
- **`values`:** één waarde per regel. Een komma of punt als decimaalteken mag allebei, en eenheden zoals "kg" worden genegeerd.
- **`dates`:** één datum per regel, in ISO 8601. Gebruik in de opdracht de actie *Formatteer datum* met de optie ISO 8601.
- **Vetpercentage:** `21,4` en `0,214` worden allebei goed verwerkt.

Het antwoord is bijvoorbeeld `{"ontvangen": 2, "nieuw": 1}`.

## Meldingen
De herinnering gaat via de Home Assistant Companion-app (`notify.mobile_app_*`). Kies het apparaat in Instellingen en stuur een testmelding om te controleren of het werkt. Je krijgt alleen een melding als je die dag nog niet getraind hebt.

## Video's per oefening
Zet een MP4 in `app/static/media/` met de naam van de oefening. De app gebruikt dan de video in plaats van de stokfiguur. De bestandsnamen zijn:
- `pushups.mp4`
- `squats.mp4`
- `plank.mp4`
- `lunges.mp4`
- `burpees.mp4`
- `climbers.mp4`

## Opties
- **`demo`:** gebruikt een aparte database met nepgegevens. Je echte data blijft onaangeroerd.
