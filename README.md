# veerman-fit

Fit is een eigen web-app voor een dagelijkse training zonder apparatuur. De app houdt je streak bij en toont je voortgang, met gewicht en vetpercentage uit Apple Gezondheid (via de Home Assistant Companion-app). Hij draait als add-on in Home Assistant OS, op de Raspberry Pi, en staat los van Veerman Home (Thuis).

## Installeren
1. In Home Assistant: **Instellingen → Add-ons → Add-on-winkel**. Kies rechtsboven **⋮ → Repositories** en voeg `https://github.com/veermanp0706/veerman-fit` toe.
2. Zoek **Fit** in de winkel en klik op **Installeren**.
3. Zet **Starten bij opstarten** en **Toon in zijbalk** aan en klik op **Starten**.
4. Open de app:
   - via de zijbalk: **Fit**
   - rechtstreeks: `http://<lokaal-ip-pi>:8100` (thuis) of `http://<tailscale-ip>:8100` (onderweg)
5. Op de iPhone: open het rechtstreekse adres in Safari, tik op **Deel** en kies **Zet op beginscherm**.

## Bijwerken
Upload de gewijzigde bestanden via de GitHub-webinterface. Klik daarna in Home Assistant op **Controleren op updates → Bijwerken**.

## Structuur
```
repository.yaml
fit/
  config.yaml   Dockerfile   DOCS.md   CHANGELOG.md
  app/
    main.py        HTTP-server en API (poort 8100)
    storage.py     SQLite in /data/fit.db
    program.py     58 oefeningen, dagtypes en niveaus 1–6
    training.py    trainingen, streak, niveauvoorstel
    health.py      hulpfuncties voor metingen
    hasensors.py   Gezondheid-sensoren uit de Companion-app
    activity.py    stappen, slaap en rusthartslag per dag
    insight.py     reeksen voor de grafieken
    notify.py      pushmeldingen en dagelijkse herinnering
    demo.py        demomodus (aparte demo.db)
    static/        frontend (vanilla JS), figures-data.js, manifest, iconen, media/
tools/
  figures_gen.py   genereert de stokfiguren (fit/app/static/figures-data.js)
  figures_sheet.py contactsheet om de figuren te controleren
```

## Lokaal draaien (op de Mac)
```
cd fit/app
DATA_DIR=/tmp/fit DEMO=1 python3 main.py
```
Open daarna http://localhost:8100. Met `DEMO=1` krijg je een jaar nepgeschiedenis in een aparte database.
