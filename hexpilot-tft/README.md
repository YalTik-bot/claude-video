# HexPilot TFT

TFT-assistent met AI-aanbevelingen, auto-buy, comp-database, en opponent tracking.

## Vereisten

- **Windows 10/11** (TFT draait op Windows)
- **Python 3.11+**
- **Tesseract OCR** — nodig voor shop-reading

### Tesseract installeren

1. Download: https://github.com/UB-Mannheim/tesseract/wiki
2. Installeer naar `C:\Program Files\Tesseract-OCR`
3. Voeg toe aan PATH, of stel in `pytesseract`:
   ```python
   pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
   ```

## Installatie

```bash
cd hexpilot-tft
pip install -r requirements.txt
```

## Starten

```bash
python main.py
```

## Hotkeys

| Toets | Functie |
|-------|---------|
| **F1** | Auto-buy aan/uit — koopt automatisch comp-units uit de shop |
| **F4** | Comp-venster — toont welke items op welke champions |
| **F7** | AI Bot aan/uit — geeft swap/add-aanbevelingen |
| **F8** | Positionering aan/uit |
| **F9** | Handmatig vernieuwen |
| **Esc** | Afsluiten |

## Hoe het werkt

1. **Start TFT** in 1920×1080 resolutie
2. **Start HexPilot** — het venster verschijnt rechts naast je game
3. **F7** activeert de AI Bot die je board analyseert en swaps voorstelt
4. Kies een comp uit het **Meta** tabblad of laat de AI er een voorstellen
5. Klik **Apply** op een comp → auto-buy weet nu welke units te kopen
6. **F1** activeert auto-buy → het koopt automatisch je comp-units uit de shop

## Tabs

- **AI Bot** — board strength bar, AI-aanbevelingen, shop tier-ratings, synergies
- **Comps** — aanbevolen comps op basis van je huidige board
- **Meta** — alle meta-comps met top-4 rates, doorzoekbaar op champion
- **Opponents** — track tegenstanders, win-percentages, wie je kan tegenkomen
- **Saved** — sla je board op en laad het later weer in

## Schermresolutie

Standaard gekalibreerd voor 1920×1080. Pas de coördinaten aan in `config.py` voor andere resoluties.

## Disclaimer

Dit is een educatief project. Gebruik op eigen risico.
