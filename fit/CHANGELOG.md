# Changelog

## 0.2.3 – 29 november 2026
- Het getal bij gewicht en vet is nu de meest recente losse meting, niet het gemiddelde van die dag.
- Nieuw controle-adres `/api/metingen?type=bodyfat` (of `weight`): alle losse metingen van de laatste 14 dagen met tijd en bron.

## 0.2.2 – 29 november 2026
- Verbinding met Home Assistant gerepareerd: het toegangstoken wordt nu ook gevonden als s6-overlay de omgeving leegmaakt.
- Instellingen toont een melding met de reden als Home Assistant niet bereikbaar is; het logboek meldt bij het starten of de verbinding werkt.
- Geen foutmeldingen meer in het logboek als de ingress-proxy een verbinding sluit (ConnectionResetError).

## 0.2.1 – 29 november 2026
- Sensoren worden beter herkend (o.a. `…_weight` en `…_body_fat_percentage`, ook zonder eenheid).
- De keuzelijst in Instellingen toont nu alle sensoren met een getal, de waarschijnlijkste bovenaan, met eenheid en entiteit-ID.

## 0.2.0 – 29 november 2026
- Gewicht en vetpercentage komen nu automatisch binnen via de Apple Gezondheid-sensoren van de Home Assistant Companion-app. Kies de sensoren in Instellingen; Fit vult ook de laatste 10 dagen aan uit de historie van Home Assistant.
- De sync via een iOS-opdracht (token en `/api/gezondheid`) is verwijderd.

## 0.1.1 – 29 november 2026
- Nieuw app-icoon: torso van glas met limoen gloed (beginscherm, add-on-winkel).

## 0.1.0 – 29 november 2026
Eerste versie (MVP):
- **Training:** een dagelijkse training met timer, rust met piepjes, het vastleggen van herhalingen en tijden, en geanimeerde stokfiguren per oefening.
- **Streak en voortgang:** de streak, je weekdoel en zes niveaus, met een voorstel om op te schuiven.
- **Inzicht:** grafieken van gewicht en vetpercentage, je consistentie en de voortgang per oefening.
- **Apple Gezondheid:** een eenmalige import van de export (zip) en een dagelijkse sync via een iOS-opdracht met token.
- **Herinnering:** een dagelijkse pushmelding via de Home Assistant Companion-app.
- **Overig:** een demomodus met een aparte database, en een PWA-manifest met iconen voor op het beginscherm.
