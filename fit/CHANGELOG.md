# Changelog

## 1.1.1 – 29 december 2026
- **Zelfde gewicht als vorige keer telt nu mee:** weeg je precies hetzelfde, dan verandert de gewichtssensor in Home Assistant niet. Een nieuw vetpercentage zonder gewicht erbij krijgt daarom het gewicht van de vorige weging. Gemiste wegingen worden eenmalig aangevuld.
- **Doellijn** in de gewichtsgrafiek loopt over de hele breedte.

## 1.1.0 – 29 december 2026
- **Trainingskalender** op het Training-tabblad (in plaats van "Laatste trainingen"): per maand je trainingsdagen, reeksen en geplande dagen, met maandtotalen. Tik op een dag voor de details en records van die training.
- **Rangen:** van Rekruut tot Kolonel. Elke training telt, een testdag dubbel. Je rang staat bovenaan Vandaag; tik erop voor alle rangen.
- **Records en mijlpalen:** na een training zie je nieuwe records per oefening, mijlpalen (trainingen, herhalingen, dagen op rij) en een bevordering.
- **Testdag elke 4 weken:** max push-ups, plank en squats in 1 minuut, met vergelijking met de vorige keer. "Liever morgen" schuift hem een dag op.
- **Maanduitdaging:** elke maand een ander doel (push-ups, squats, plank of burpees) dat met je meegroeit.
- **Jaaroverzicht:** van 28 december tot en met 7 januari staat "Jouw jaar" op Vandaag.
- **Doelgewicht:** stel het in bij Instellingen. Op Vandaag zie je hoeveel je nog te gaan hebt, wanneer je het ongeveer haalt en een stippellijn in de grafiek.

## 1.0.7 – 22 december 2026
- **Oefeningen beter op je niveau:**
  - Elk niveau kiest vooral oefeningen op of net boven dat niveau.
  - Een makkelijkere oefening krijgt meer herhalingen, een zwaardere iets minder.
  - Vanaf niveau 3 komt er een extra core- of rugoefening in plaats van de lichte stabiliteitsoefening.
- **Doel groeit met je mee:** haalde je vorige keer het doel in alle sets, dan ligt het nu ongeveer 10% hoger (minstens 1 herhaling of 5 s). Haalde je het niet, dan blijft het doel gelijk.
- **Metingen: één regel per weging** (gewicht en vet samen), de laatste 6, met "Toon 6 oudere wegingen".
- **Alleen echt nieuwe metingen:** dezelfde waarde die de sensor opnieuw doorgeeft (bijvoorbeeld na een herstart) wordt niet meer opgeslagen. Bestaande dubbele metingen worden eenmalig opgeruimd.

## 1.0.6 – 10 december 2026
- Naam in de add-on-winkel is nu **Veerman Fit**, met een beschrijving die past bij de app: dagelijkse training met je gewicht erbij.

## 1.0.5 – 10 december 2026
- **Spiergroepen wisselen elkaar af:** dezelfde groep komt nooit meer twee keer direct na elkaar.
  - *Bovenlijf:* duwen, rug, duwen, rug, core, stabiliteit.
  - *Benen:* squat, hinge, core, lunge, sprong, stabiliteit.
  - *Core en conditie:* core, cardio, core, rug, core, cardio.
- Een training die al voor vandaag klaarstaat, blijft zoals hij is.

## 1.0.4 – 9 december 2026
- **Bovenrij tijdens de training:** onder elk streepje een klein figuurtje van die oefening (klaar: groen, bezig: in een kader, nog te doen: grijs).
- **Aftelcirkel bij oefeningen op tijd,** met de tijd groot in het midden. Na 0 telt hij door in groen. De knop zegt "Set 1 klaar".
- **Cijfers met vaste breedte** in het aftelgetal, de timer en de verstreken tijd: niets verspringt meer.
- **Speed skaters opnieuw gemaakt:** zijwaarts springen, landen op een gebogen been, ander been kruist achter, armen zwaaien mee.
- De tekst over de piepjes onder de rust is weg.

## 1.0.3 – 8 december 2026
- **Sets direct zichtbaar** tijdens een oefening: een blokje per set, met een vinkje en je aantal (klaar), groen (bezig) of het doel (nog te doen). De knop noemt de set: "Set 2 klaar".
- **Volgende oefening tijdens de rust:** een kleine bewegende versie van de animatie, met het aantal sets × herhalingen en welke set er komt.
- **Stokfiguren gerepareerd:**
  - *Tuck jump:* met afzet en realistische sprong.
  - *Zijwaarts beenheffen:* betere houding van benen en arm.
  - *Voeten:* de juiste kant op bij eenbenige push-up, eenbenige deadlift, eenbenig bruggetje, quadraplex, superman, prone row, zwemmer, W-raise, zijsteun en tuck twist.
  - *Armen:* zwaaien naar voren bij squatsprong en sprong met gespreide benen; handen achter het hoofd bij fietsen op de rug; ellebogen buigen niet meer de verkeerde kant op bij brede push-up, hand-release push-up en shoulder taps.
  - *Jumping jacks en halve jacks:* nu met echte sprong.

## 1.0.2 – 7 december 2026
- **Gewicht met periode:** kies **3 mnd**, **Jaar** of **5 jaar** boven de grafiek. De app onthoudt je keuze.
- **Elke weging is een punt** in de grafiek, met een lijn ertussen (geen gemiddelde meer). Meerdere metingen op één dag tellen als één punt.
- **Verschil volgt de periode** ("−1,8 kg in 3 maanden"), met daaronder het verschil met je vorige meting.
- **Kleuren:** gewicht in groen (getal, lijn en linker as), vet in violet; de toelichtingen eronder in wit.

## 1.0.1 – 7 december 2026
- **Trainingskaart duidelijker:** in plaats van "Dag 1 van 3" staat er *Vandaag* met de naam van de training, en daaronder welke trainingen erna komen.
- **De ring toont je reeks** (dagen op rij) en loopt vol naar de volgende mijlpaal: 7, 14, 30, 60 en 100 dagen. Onder de kaart staat hoeveel dagen het nog is, en je record. "0 van 7 deze week" is vervallen.

## 1.0.0 – 7 december 2026
- **Terug naar de kern: training.** De app heeft nog twee tabbladen: Vandaag en Training.
- **Vandaag:** de trainingskaart en één kaart *Gewicht* met je laatste gewicht en vetpercentage, het verschil sinds je eerste meting en een grafiek van de laatste 3 maanden (gewicht op de linker as, vet op de rechter as).
- **Verwijderd:** het tabblad Inzicht (grafieken, 12-wekengrid, voortgang per oefening), stappen, slaap en rusthartslag, en het stappendoel. Bij Apple Gezondheid koppel je alleen nog gewicht en vetpercentage.

## 0.9.0 – 6 december 2026
- **Voeding verwijderd:** het tabblad Voeding, de Lifesum-gegevens, het kcal-dagdoel en het importeren van de Gezondheid-export zijn weg. Onderin staan nu drie tabbladen: Vandaag, Training, Inzicht.
- **Nieuw op Vandaag:**
  - *Beweging:* stappen tegenover je stappendoel, met afstand en verdiepingen.
  - *Herstel:* slaap van afgelopen nacht en je rusthartslag.
  - *Deze week:* per dag getraind en stappendoel gehaald.
- **Nieuw op Inzicht:** stappen per dag (met stippellijn voor je doel), slaap per nacht en rusthartslag. Periode kiezen kan nu ook per **week**.
- **Instellingen:** *Stappendoel* (standaard 8.000) vervangt het kcal-dagdoel. Bij Apple Gezondheid koppel je nu ook stappen, afstand, verdiepingen, slaap en rusthartslag; Fit herkent ze meestal zelf.

## 0.7.0 – 6 december 2026
- **Rustiger en consistenter**: elk tabblad heeft één taak en dezelfde opbouw (kop met tandwiel rechtsboven, kaarten met een kop in kapitalen, één groot getal en een toelichting).
  - **Vandaag** is een samenvatting met vier kaarten: *Training* (reeks, training van vandaag, stil-schakelaar, start), *Voeding* (kcal tegen je dagdoel, voedingsstoffen, verdeling per maaltijd), *Lichaam* (laatste gewicht en vet, verschil met een week eerder) en *Deze week* (per dag getraind en binnen/boven dagdoel).
  - **Voeding** opent direct op Dag, Week en Maand uit Lifesum, met een ring voor je dagdoel (amber als je erboven zit).
  - **Training** en **Inzicht** krijgen dezelfde kop; Inzicht zet de periodekeuze over de volle breedte, net als Voeding.
- **Verwijderd:** weekmenu, eigen maaltijden en boodschappen, en de kaart *Vanavond*. Eerder ingevoerde maaltijden blijven in de database, maar worden niet meer getoond.
- **Maaltijdkleuren:** ontbijt amber, lunch blauw, diner roze, snacks mint. Limoen blijft voor training en voortgang, violet voor vetpercentage.
- Instellingen is vanaf elk tabblad bereikbaar via het tandwiel rechtsboven.

## 0.6.0 – 5 december 2026
- **Voeding per maaltijd** (nieuw scherm, via *Vandaag gegeten* op Voeding): kies **Dag**, **Week** of **Maand** en blader terug in de tijd.
  - **Dag:** totaal kcal (met je dagdoel), verdeling over ontbijt, lunch, diner en snacks, eiwit/koolhydraten/vet in grammen en als aandeel, per maaltijd een rij, en vezels, suiker, verzadigd vet, natrium en water.
  - **Week en maand:** staafgrafiek per dag opgebouwd uit de maaltijden (met y-as in kcal en het gemiddelde), gemiddelden per maaltijd en voedingsstoffen; de maand vergelijkt met de vorige maand.
  - **Producten:** tik op een maaltijd voor de producten met hoeveelheid, kcal en voedingsstoffen.
  - Alles komt uit Lifesum via Apple Gezondheid: maaltijdtype, productnaam en hoeveelheid staan bij elke meting.
- **Kaart Vandaag gegeten** op Voeding vervangt *Uit Lifesum*: kcal per maaltijd tot nu toe en hoeveel je nog over hebt tot je dagdoel.
- **Dagdoel energie** in Instellingen → Voeding.
- **Onvolledige dagen** (onder 800 kcal) tellen niet mee in gemiddelden en zijn lichter getekend; ook in *Eten en gewicht* (Inzicht).
- **Import per product:** elk gelogd product wordt apart bewaard (op het unieke product-ID van Lifesum). Twee producten met evenveel kcal in dezelfde maaltijd gaan daardoor niet meer verloren, en producten die je in Lifesum verwijdert verdwijnen bij de volgende import. **Importeer je Gezondheid-export na het bijwerken één keer opnieuw.**

## 0.5.1 – 5 december 2026
- **Import onderzoekt je voedingsgegevens:** na het importeren van je Gezondheid-export toont Instellingen onder *Voeding in je export* wat apps zoals Lifesum naar Gezondheid schrijven: welke voedingsstoffen, of er productnamen en extra gegevens (zoals het type maaltijd) bij staan, en op hoeveel tijdstippen per dag. Met *Kopieer rapport* kun je het geheel delen. Dit is de basis voor *Voeding per maaltijd*.
- De import onthoudt nu uit welke app een meting komt, en leest ook vezels, suiker, verzadigd vet, natrium, kalium, cholesterol en water in.

## 0.5.0 – 5 december 2026
- **Trainingen in balans: 3-daagse cyclus** *Bovenlijf → Benen → Core en conditie*, steeds herhaald. Elke spiergroep komt zo 2–3× per week aan bod met minstens 48 uur rust, en duwen en rug zijn ongeveer gelijk verdeeld (gebaseerd op de meta-analyse van Schoenfeld e.a.: minstens 2× per week per spiergroep, ±10 sets per week).
  - Bovenlijf: 2× duwen, 2× rug, core, stabiliteit. Benen: squat, lunge, heup/hamstring, kuit of explosief, core, stabiliteit. Core en conditie: 3× core, 2× conditie, rug.
  - De drill-dag vervalt.
- **Nieuwe oefeningen** (64 in totaal): back widow, W-raise, good morning en omgekeerde plank (rug), en de stille conditie-oefeningen *marcheren met hoge knieën* en *burpee zonder sprong*, allemaal met stokfiguur.
- **Stille training:** schakelaar op Vandaag die alle spring- en renoefeningen vervangt door stille. Gaat automatisch aan vóór een tijd naar keuze (Instellingen, standaard 08:00).
- **Zelf wisselen:** ⇄ (in Training en tijdens de training) opent een keuzelijst met de andere oefeningen uit dezelfde groep, met per oefening *stil* of *springt*, een filter *Alleen stil* en de optie *Andere groep*.
- **Training-tab:** kaart *Balans afgelopen 7 dagen* met sets per spiergroep tegen het doel, en welke dag de komende dagen aan de beurt is. Vandaag toont de dagfocus (dag 1, 2 of 3 van de cyclus).
- **Grafieken met y-assen:** links de as voor gewicht (kg), rechts de as voor vet (%) of energie (kcal), met de eenheid bovenaan elke as in de kleur van de lijn en een legenda. Geldt voor Vandaag, Inzicht, *Eten en gewicht* en *Per oefening*.
- De aftelcirkel bij rust loopt vloeiend mee (elk beeldframe) in plaats van met schokjes.

## 0.4.1 – 1 december 2026
- **Set-knop betrouwbaar:** een set wordt direct afgemeld en op de achtergrond opgeslagen (bij een trage verbinding probeert de app het opnieuw). Een dubbele tik telt niet meer dubbel, en een tik die bedoeld was voor *Rust overslaan* meldt niet per ongeluk de volgende set af.
- **Duidelijkere piepjes** bij de timer van een set en bij rust: vanaf 5 seconden elke seconde een kort piepje, bij 0 een lange piep.
- **Stokfiguren nagelopen en gerepareerd:**
  - Push-ups (alle varianten): de handen blijven op hun plek en de ellebogen buigen naar achteren-boven; je zakt tot vlak boven de grond.
  - Hand-release, pike push-up, schoudertikken en Spiderman push-up kloppen nu met de uitleg.
  - Beenheffen, gebogen beenheffen en flutter kicks: armen langs je lichaam in plaats van boven je hoofd.
  - Y-T-W en omgekeerde sneeuwengel worden van bovenaf getoond, zodat je de armstanden ziet.
  - Fire hydrant: de knie gaat opzij in plaats van naar achteren. Zijwaartse lunge en half-squat zijwaarts in vooraanzicht, met beide benen even goed zichtbaar.
  - Prone row: de ellebogen gaan naar achteren zonder door de vloer.
  - Alle bewegingen draaien nu in een boog in plaats van recht door het lichaam te schuiven.

## 0.4.0 – 29 november 2026
- **Voeding** (nieuw tabblad, volgens het design in het canvas):
  - **Vanavond:** de maaltijd van vandaag met jouw kcal en eiwit en je tip voor je bord.
  - **Weekmenu:** per dag een avondmaaltijd kiezen, per week bladeren. *Lege dagen invullen* kiest maaltijden die je de afgelopen twee weken niet at en die die week nog niet op het menu staan.
  - **Maaltijden:** jullie vaste avondmaaltijden met ingrediënten, jouw portie (kcal, eiwit) en een tip. Je ziet wanneer je een maaltijd het laatst at en hoe vaak dit jaar.
  - **Boodschappen:** alle ingrediënten van het weekmenu, dubbele samengevoegd en ingedeeld in groente en fruit, vlees en vis, zuivel en eieren, voorraad en overig (op trefwoord). Vink af wat je al in huis hebt.
  - **Uit Lifesum:** gemiddelde energie, eiwit, koolhydraten en vet van de laatste 7 dagen, met een staaf per dag, via je Gezondheid-export.
- **Inzicht:** nieuwe kaart *Eten en gewicht* met je gemiddelde kcal per week onder je gewichtslijn.

## 0.3.2 – 29 november 2026
- Inzicht → **Alles** begint nu op 1 januari 2024.
- Vloeiendere grafieken op alle schermen: de lijnen zijn gebogen in plaats van hoekig (zonder door te schieten voorbij de echte waarden), en het gemiddelde loopt over 7 dagen (maand), 14 dagen (jaar) of 28 dagen (alles).

## 0.3.1 – 29 november 2026
- Elke training duurt nu 12–15 minuten: het aantal sets wordt per training aangepast aan de doelen en je rusttijd. Verander je de rusttijd, dan wordt het plan van vandaag opnieuw passend gemaakt (zolang je nog niet begonnen bent).
- Training → Alle oefeningen (en de oefeningen van vandaag): tik op een oefening voor uitleg, animatie en je doel.

## 0.3.0 – 29 november 2026
- **58 oefeningen** zonder hulpmiddelen, uit de trainingsprogramma's van het Amerikaanse leger (FM 7-22: Preparation Drill, Conditioning Drills 1–3, 4 for the Core, Hip Stability Drill, ACFT) en de mariniers. Zes groepen: duwen, benen, core, rug, conditie en stabiliteit.
- **Afwisseling:** vier dagtypes die rouleren (A duwen en core, B benen en conditie, C rug, core en stabiliteit, D drill-dag). Oefeningen uit de laatste twee trainingen komen niet terug; push-up, squat en plank keren als anker geregeld terug.
- **Wisselen:** in het Training-tabblad en tijdens de training kun je een oefening wisselen voor een andere uit dezelfde groep.
- **Stokfiguren:** voor elke oefening een geanimeerde stokfiguur, met één skelet en vaste verhoudingen (gegenereerd door `tools/figures_gen.py`).
- **Metingen:** in Instellingen een overzicht van je metingen, waarin je foute metingen kunt verbergen. Sensorwaarden die meer dan 25% afwijken van je recente metingen worden als "afwijkend" gemarkeerd en tellen pas mee na goedkeuring.
- Doelen en niveaus schalen per oefening mee; je oude trainingen blijven gewoon zichtbaar.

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
