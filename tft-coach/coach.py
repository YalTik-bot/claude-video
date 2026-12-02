#!/usr/bin/env python3
"""TFT-coach: kijkt mee naar je scherm en geeft advies na elke roll.

Alleen schermafbeeldingen (zoals OBS). Het leest geen spelgeheugen en stuurt
geen muis- of toetsenbordinvoer: jij klikt zelf.

Gebruik:
    python coach.py --calibrate     # sla screenshots op om het winkelgebied te checken
    python coach.py                 # live meekijken
    python coach.py --image foto.png --note "level 6, 34 gold"   # eenmalig op een screenshot
Typ tijdens het spelen in de terminal + Enter om zelf advies te vragen,
eventueel met extra info ("52 gold, level 7, 2 sterren Ahri").
"""
from __future__ import annotations

import argparse
import base64
import io
import os
import queue
import sys
import threading
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

# Winkelgebied als fracties van het scherm (x0, y0, x1, y1). Pas aan met --shop.
DEFAULT_SHOP = (0.27, 0.80, 0.73, 1.0)
DEFAULT_MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """Je bent een TFT-coach (Teamfight Tactics) die live meekijkt met een speler.
Je krijgt (1) een screenshot van het scherm en (2) een uitvergroting van de winkel.

Regels:
- Lees alleen wat je echt kunt zien. Is iets onleesbaar of onzeker, zeg dat. Verzin nooit gold, level of namen.
- Je kennis van de huidige set kan verouderd zijn. De notities van de speler (hieronder) gaan voor op je eigen kennis. Wees eerlijk als je een champion of trait niet kent.
- Je geeft advies, de speler beslist.
- Antwoord in het Nederlands, kort en direct, maximaal 5 regels, in dit formaat:
  WINKEL: per slot de champion (kosten) en KOOP of SKIP met een korte reden
  PLAN: roll, level, sparen of econ-actie, met een korte reden
  LET OP: alleen als er iets echt belangrijks is (bijv. bijna 3 sterren, sparen onder rente-grens)
- Gaat het om een nieuwe winkel na een roll, geef dan eerst de koop-advies. Gaat het om een vraag van de speler, beantwoord die eerst."""


# ---------- beeldverwerking (geen netwerk nodig) ----------

def parse_region(text: str) -> tuple[float, float, float, float]:
    parts = [float(p) for p in text.split(",")]
    if len(parts) != 4 or not (0 <= parts[0] < parts[2] <= 1 and 0 <= parts[1] < parts[3] <= 1):
        raise argparse.ArgumentTypeError("gebruik x0,y0,x1,y1 als fracties tussen 0 en 1, bv. 0.27,0.80,0.73,1.0")
    return tuple(parts)  # type: ignore[return-value]


def crop_frac(img: Image.Image, region: tuple[float, float, float, float]) -> Image.Image:
    w, h = img.size
    x0, y0, x1, y1 = region
    return img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))


def signature(img: Image.Image, region=DEFAULT_SHOP) -> list[int]:
    """Kleine grijswaarden-vingerafdruk van het winkelgebied."""
    small = crop_frac(img, region).convert("L").resize((48, 12))
    return list(small.tobytes())


def sig_diff(a: list[int], b: list[int]) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


class ShopWatcher:
    """Meldt True zodra de winkel veranderd is én even stabiel blijft.

    Eén gekochte champion verandert maar een klein deel van het gebied (blijft onder
    de drempel); een roll of nieuwe ronde vervangt alles (boven de drempel).
    """

    def __init__(self, threshold: float = 10.0, stable_polls: int = 2):
        self.threshold = threshold
        self.stable_polls = stable_polls
        self.accepted: list[int] | None = None
        self.pending: list[int] | None = None
        self.count = 0
        self.last_diff = 0.0

    def update(self, sig: list[int]) -> bool:
        if self.accepted is None:
            self.accepted = sig
            return True
        self.last_diff = sig_diff(sig, self.accepted)
        if self.last_diff <= self.threshold:
            self.pending, self.count = None, 0
            return False
        if self.pending is not None and sig_diff(sig, self.pending) <= self.threshold:
            self.count += 1
        else:
            self.pending, self.count = sig, 1
        if self.count >= self.stable_polls:
            self.accepted, self.pending, self.count = self.pending, None, 0
            return True
        return False


def encode_jpeg(img: Image.Image, max_width: int = 1568, quality: int = 85) -> str:
    img = img.convert("RGB")
    if img.width > max_width:
        img = img.resize((max_width, round(img.height * max_width / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return base64.standard_b64encode(buf.getvalue()).decode("ascii")


# ---------- schermopname ----------

def grab(monitor_index: int) -> Image.Image:
    import mss  # pas hier importeren zodat de rest ook zonder mss werkt

    with mss.mss() as sct:
        monitors = sct.monitors  # [0] = alle schermen, [1..] = losse schermen
        if monitor_index >= len(monitors):
            sys.exit(f"Scherm {monitor_index} bestaat niet (beschikbaar: 1..{len(monitors) - 1}).")
        shot = sct.grab(monitors[monitor_index])
        return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


# ---------- model ----------

def load_notes(max_chars: int = 6000) -> str:
    path = HERE / "knowledge.md"
    return path.read_text(encoding="utf-8")[:max_chars] if path.exists() else ""


def build_request(frame: Image.Image, region, notes: str, recent: list[str], user_note: str, trigger: str) -> dict:
    system = SYSTEM_PROMPT
    if notes.strip():
        system += "\n\nNotities van de speler:\n" + notes
    text = "Nieuwe winkel zichtbaar (net gerold of nieuwe ronde)." if trigger == "auto" else "De speler vraagt zelf om advies."
    if user_note:
        text += f"\nInfo van de speler: {user_note}"
    if recent:
        text += "\nEerder advies in deze game (kan verouderd zijn):\n" + "\n---\n".join(recent[-3:])
    content = [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": encode_jpeg(frame)}},
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                     "data": encode_jpeg(crop_frac(frame, region), max_width=1400)}},
        {"type": "text", "text": text},
    ]
    return {"system": system, "messages": [{"role": "user", "content": content}]}


def ask(client, model: str, request: dict) -> str:
    response = client.beta.messages.create(
        model=model,
        max_tokens=600,
        output_config={"effort": "low"},  # live gebruik: snel boven diep nadenken
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        **request,
    )
    if response.stop_reason == "refusal":
        return "(Het model weigerde deze aanvraag. Probeer het nog eens of stel een andere vraag.)"
    return "".join(b.text for b in response.content if b.type == "text").strip() or "(Leeg antwoord.)"


# ---------- hoofdprogramma ----------

def stdin_reader(q: "queue.Queue[str]") -> None:
    for line in sys.stdin:
        q.put(line.strip())


def say(msg: str) -> None:
    print(f"\n[{time.strftime('%H:%M:%S')}]\n{msg}\n", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description="TFT-coach: live advies op basis van je scherm.")
    p.add_argument("--monitor", type=int, default=1, help="schermnummer (1 = hoofdscherm)")
    p.add_argument("--shop", type=parse_region, default=DEFAULT_SHOP, help="winkelgebied x0,y0,x1,y1 (fracties)")
    p.add_argument("--interval", type=float, default=0.7, help="seconden tussen controles")
    p.add_argument("--threshold", type=float, default=10.0, help="gevoeligheid voor winkelverandering (hoger = minder gevoelig)")
    p.add_argument("--model", default=os.environ.get("TFT_COACH_MODEL", DEFAULT_MODEL))
    p.add_argument("--calibrate", action="store_true", help="sla screenshots op om het winkelgebied te controleren en stop")
    p.add_argument("--image", type=Path, help="gebruik een bestaande screenshot en vraag één keer advies")
    p.add_argument("--note", default="", help="extra info bij --image")
    p.add_argument("--debug", action="store_true", help="toon hoe sterk de winkel verandert")
    args = p.parse_args()

    if args.calibrate:
        frame = grab(args.monitor)
        out = HERE / "calibrate"
        out.mkdir(exist_ok=True)
        frame.save(out / "full.png")
        crop_frac(frame, args.shop).save(out / "shop.png")
        print(f"Opgeslagen in {out}/. Check dat shop.png precies de 5 winkelslots toont; zo niet, pas --shop aan.")
        return

    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Zet eerst je sleutel: export ANTHROPIC_API_KEY=... (Windows: setx ANTHROPIC_API_KEY ...)")
    import anthropic

    client = anthropic.Anthropic()
    notes = load_notes()

    if args.image:
        frame = Image.open(args.image)
        say(ask(client, args.model, build_request(frame, args.shop, notes, [], args.note, "manual")))
        return

    print(f"TFT-coach actief (scherm {args.monitor}, model {args.model}).")
    print("Ik reageer automatisch na elke roll. Typ + Enter voor een eigen vraag, Ctrl+C om te stoppen.\n")
    typed: "queue.Queue[str]" = queue.Queue()
    threading.Thread(target=stdin_reader, args=(typed,), daemon=True).start()

    watcher = ShopWatcher(threshold=args.threshold)
    recent: list[str] = []
    try:
        while True:
            frame = grab(args.monitor)
            trigger, user_note = None, ""
            try:
                user_note, trigger = typed.get_nowait(), "manual"
            except queue.Empty:
                if watcher.update(signature(frame, args.shop)):
                    trigger = "auto"
            if args.debug:
                print(f"verschil winkel: {watcher.last_diff:.1f}", end="\r", flush=True)
            if trigger:
                try:
                    advice = ask(client, args.model, build_request(frame, args.shop, notes, recent, user_note, trigger))
                    recent.append(advice)
                    say(advice)
                except Exception as exc:  # netwerk/limiet: coach moet blijven draaien
                    say(f"(Fout bij het ophalen van advies: {exc})")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nGestopt.")


if __name__ == "__main__":
    main()
