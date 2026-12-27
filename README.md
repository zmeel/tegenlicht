# Tegenlicht

Een gewichtloos 3D-duel in de browser, in de tunnels van een ondergrondse lichtcentrale. Je vliegt tegen computerrivaal Dorn, tegen een tweede speler, of met z'n tweeën tegen Dorn. Onderweg pak je wapens op. Wie het eerst vijf punten heeft, wint.

![Jouw schip jaagt Dorn door een tunnel](film/stills/tegenlicht-still-1.png)

*Dit is een vooraf gerenderde still, geen beeld uit het spel.*

## Starten

Met Docker:

```sh
docker compose up -d --build
```

Open daarna http://localhost:8080 op dezelfde computer. Vanaf andere apparaten kom je er alleen via een reverse proxy bij, zie Op een Synology-NAS.

Zonder Docker, met Node.js 20 of nieuwer:

```sh
npm ci
npm start
```

Een eenvoudige webserver die alleen de map `app` toont werkt ook, maar dan kun je alleen tegen Dorn spelen. Na het bouwen heeft het spel geen internet nodig. Het beeld wordt berekend op het apparaat waarop je speelt, niet in de container.

## Samen spelen

1. Kies in het menu Tegen elkaar of Samen tegen Dorn.
2. Klik op Kopieer link en stuur die naar je medespeler, of laat dezelfde code van zes tekens invullen.
3. Klik allebei op Start.

Je speelt tegen Dorn tot de ander ook start. Daarna begint na drie tellen een nieuw duel. Wie het eerst op Start klikte, bepaalt de speelvorm en hoe sterk Dorn is. Vertrekt de ander, dan speel je verder tegen Dorn. Met Alleen kan niemand meedoen.

Tijdens een pauze blijf je beschikbaar. Doet er iemand mee, dan begint het duel pas als jij op Verder klikt.

Testen op één computer kan met twee vensters naast elkaar. Druk op M om de muis los te maken en klik in het andere venster om daar te sturen.

Alleen wie dezelfde code heeft, kan meedoen en ziet je naam. De code blijft gelijk tot je op Nieuwe code klikt.

Samen tegen Dorn tellen jullie punten bij elkaar op. Dorn kan dan meer hebben, en je kunt elkaar niet raken.

## Op een Synology-NAS

1. Zet deze map op de NAS en maak er in Container Manager een project van, of voer in die map `docker compose up -d --build` uit. Voor het bouwen is internet nodig.
2. Maak in DSM bij Configuratiescherm, Aanmeldingsportaal, Geavanceerd, Reverse Proxy een regel. Bron: https met een eigen subdomein. Doel: http, `localhost`, poort 8080.
3. Kies in die regel bij Aangepaste koptekst voor Maken, WebSocket.
4. Zet in je router alleen de https-poort van de NAS open, niet poort 8080.

Zie je in het menu de keuze Samen, dan staat het goed. Ontbreekt die, controleer dan stap 3. Het spel moet op een eigen subdomein staan, niet in een submap.

Een andere reverse proxy moet hetzelfde doen: `Host` ongewijzigd doorgeven, WebSocket doorlaten en het bezoekersadres achteraan `X-Forwarded-For` zetten.

Wil je het zonder proxy in je eigen netwerk gebruiken, zet dan in `docker-compose.yml` de poort op `"8080:8080"` en haal `TRUSTED_PROXY` weg.

## Veiligheid

- De pagina zelf is voor iedereen met het adres te openen. Meedoen kan alleen met de code.
- De server geeft alleen berichten tussen twee spelers door en bewaart niets. In het logboek staan geweigerde verbindingen met een ingekort adres.
- Per bezoeker zijn er hooguit zes verbindingen, en berichten en codes proberen zijn begrensd.
- De server houdt onmogelijk hoge schade tegen. Met een aangepaste browser kan iemand nog steeds valsspelen, dus speel met mensen die je vertrouwt.

## Besturing

| Toets | Actie |
|---|---|
| Muis, klik | richten, vuren |
| W A S D | vliegen |
| Spatie, C | omhoog, omlaag |
| Q, E | rollen |
| Shift | turbo |
| 1 t/m 6, muiswiel | wapen kiezen |
| V | camera wisselen |
| H | volledig of rustig scherm |
| P, Esc | pauze |
| M | muis los zonder pauze, als je samen speelt |

Op een aanraakscherm verschijnen er knoppen in beeld.

## Beeldkwaliteit

In het menu kies je Zuinig, Normaal of Mooi. Alleen op Mooi zie je lichtstralen door de waas; wordt het te zwaar, dan gaan die als eerste uit. Het spel herkent welke videokaart actief is: op een Intel-kaart, zonder videokaart of bij twijfel begint het op Zuinig, anders op Normaal. Je eigen keuze wordt per soort videokaart onthouden, alleen in je browser. Het spel verlaagt het detail zelf als je computer het niet bijhoudt, en verhoogt het weer tot je eigen keuze zodra het een tijdje soepel loopt. Blijft het te zwaar, dan pauzeert het. Is het spel onverwacht gestopt, dan start het de volgende keer in de zuinige stand. In het pauzemenu zie je hoeveel beelden per seconde je haalt.

## Wapens

| Wapen | Werking |
|---|---|
| Puls | standaardwapen, onbeperkt |
| Splinter | brede lading voor dichtbij |
| Boog | bliksemstraal op korte afstand |
| Kaatser | schijven die via de wand terugkaatsen |
| Naald | één zware, directe treffer |
| Zwerm | vier doelzoekende raketten |

## Indeling

- `app/index.html`: pagina, menu en weergave in beeld
- `app/start.js`: laadt de panelen en daarna het spel
- `app/world.js`: level, botsingen, materialen, schepen en wapenmodellen
- `app/net.js`: samen spelen, de kant van de browser
- `server/server.js`: webserver die twee spelers met dezelfde code koppelt
- `app/game.js`: vliegen, wapens, Dorn, effecten, geluid en invoer
- `app/models.js` en `app/tex/`: schepen, wapens en wandpanelen, vooraf gemaakt in Blender met `film/export.py`
- `app/vendor/`: Three.js 0.128 (MIT) en de lettertypen Unbounded en Red Hat Text (SIL Open Font License), met hun licenties
- `film/`: script en resultaat van de filmische stills

## Stills opnieuw maken

Vereist Python 3.13:

```sh
pip install bpy pillow scipy
cd film
python film.py 1 88 44 still.png
python grade.py still.npy still.png 0.85
```

Het eerste getal kiest de scène (1, 2 of 3), daarna volgen de schaal in procenten en het aantal samples.

## Modellen en panelen opnieuw maken

```sh
python film/export.py models app/models.js
python film/export.py panels a app/tex
python film/export.py panels b app/tex
```
