# Tegenlicht

Een gewichtloos 3D-duel in de browser, in de tunnels van een ondergrondse lichtcentrale. Je vliegt tegen computerrivaal Dorn, tegen een tweede speler, of met z'n tweeën tegen Dorn. Onderweg pak je wapens op. Wie het eerst vijf punten heeft, wint.

![Jouw schip jaagt Dorn door een tunnel](film/stills/tegenlicht-still-1.png)

*Dit is een vooraf gerenderde still, geen beeld uit het spel.*

## Starten

Met Docker:

```sh
docker compose up -d --build
```

Open daarna http://localhost:8080.

Zonder Docker, met Node.js 20 of nieuwer:

```sh
npm ci
npm start
```

Een eenvoudige webserver die alleen de map `app` toont werkt ook, maar dan kun je alleen tegen Dorn spelen. Na het bouwen heeft het spel geen internet nodig. Het beeld wordt berekend op het apparaat waarop je speelt, niet in de container.

## Samen spelen

1. Start het spel op één computer en zoek het IP-adres van die computer op. Op een Mac: `ipconfig getifaddr en0`.
2. De tweede speler opent in hetzelfde netwerk `http://IP-adres:8080`.
3. Kies allebei Tegen elkaar of Samen tegen Dorn en klik op Start.

Je speelt tegen Dorn tot de ander ook start. Daarna begint na drie tellen een nieuw duel. Wie het eerst op Start klikte, bepaalt de speelvorm en hoe sterk Dorn is. Vertrekt de ander, dan speel je verder tegen Dorn. Met Alleen kan niemand meedoen.

Samen tegen Dorn tellen jullie punten bij elkaar op. Dorn kan dan meer hebben, en je kunt elkaar niet raken.

De server geeft alleen berichten tussen twee spelers door. Hij bewaart niets, heeft geen wachtwoord en controleert niet op valsspelen. Hij is bedoeld voor je eigen netwerk.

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
- `app/world.js`: level, botsingen, materialen, schepen en wapenmodellen
- `app/net.js`: samen spelen, de kant van de browser
- `server/server.js`: webserver die ook twee spelers koppelt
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
