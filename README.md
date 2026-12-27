# Tegenlicht

Een gewichtloos 3D-duel in de browser. Jij vliegt tegen één computerrivaal, Dorn, door de tunnels van een ondergrondse lichtcentrale. Onderweg pak je wapens op. Wie de ander het eerst vijf keer uitschakelt, wint.

![Jouw schip jaagt Dorn door een tunnel](film/stills/tegenlicht-still-1.png)

*Dit is een vooraf gerenderde still, geen beeld uit het spel.*

## Starten

Met Docker:

```sh
docker compose up -d --build
```

Open daarna http://localhost:8080. Op een ander apparaat in je netwerk gebruik je het IP-adres van de computer waarop de container draait.

Zonder Docker kan elke eenvoudige webserver de map `app` tonen:

```sh
python3 -m http.server 8080 --directory app
```

Alles wat het spel nodig heeft zit in `app`, dus het werkt ook zonder internet. Het beeld wordt berekend op het apparaat waarop je speelt, niet in de container.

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
