# TFT-coach

Kijkt mee naar je scherm en geeft advies, ook na elke roll: welke champions uit de
winkel je moet kopen en wat je plan is (rollen, levelen, sparen).

**Wat het doet:** schermafbeeldingen maken en naar Claude sturen. **Wat het niet doet:**
spelgeheugen lezen, klikken of toetsen sturen. Jij voert alles zelf uit.

> Let op: Riot kan tools die tijdens de game beslissingen adviseren als niet toegestaan
> beschouwen. Controleer hun voorwaarden en gebruik bij voorkeur een testaccount.
> Het risico voor je account is voor jou.

## Installeren

```bash
cd tft-coach
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # Windows: setx ANTHROPIC_API_KEY ...
```

## Eerst kalibreren (belangrijk)

Start TFT, kom in een game (of de oefenmodus) en draai:

```bash
python coach.py --calibrate
```

Open `calibrate/shop.png`. Dat moet precies de 5 winkelslots met namen zijn. Past het niet,
geef het gebied zelf op als fracties van je scherm:

```bash
python coach.py --shop 0.27,0.80,0.73,1.0
```

Meerdere schermen? Kies met `--monitor 2`. Er wordt alleen dat ene scherm vastgelegd, dus
zet het spel bij voorkeur op een eigen scherm, zonder je mail of chats ernaast.

## Gebruiken

```bash
python coach.py
```

- Na elke roll of nieuwe ronde verschijnt vanzelf advies in de terminal.
- Typ zelf iets + Enter voor een vraag of extra info: `52 gold, level 7, wat doe ik?`
- Een champion kopen verandert maar één slot en triggert niets. Reageert hij te vaak of
  juist niet, test met `--debug` en pas `--threshold` aan (hoger = minder gevoelig).
- Test zonder live game op een screenshot: `python coach.py --image foto.png --note "level 6"`

## Notities (`knowledge.md`)

Het model kent set 19 niet betrouwbaar. Zet je actuele comps, items en eigen valkuilen in
`knowledge.md`; die gelden als waarheid. Dit is de grootste verbetering voor de kwaliteit.

## Model, snelheid en kosten

Standaard `claude-opus-5-5` met laag denkniveau. Een andere kiezen kan met
`--model` of `TFT_COACH_MODEL`, bijvoorbeeld `claude-haiku-5-5` voor sneller en goedkoper
advies (ik heb niet getest hoe goed dat de winkel leest). Verwacht enkele seconden
vertraging per advies. Elk advies stuurt twee afbeeldingen mee; houd de kosten in de gaten
in je Anthropic-console.

## Tests

```bash
python -m pytest -q test_coach.py
```
