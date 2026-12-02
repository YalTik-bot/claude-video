"""
Screen capture and OCR for reading TFT game state.
Uses mss for fast screenshots, pytesseract for text recognition,
and rapidfuzz for fuzzy-matching OCR output to known champion names.
"""

import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

try:
    import mss
except ImportError:
    mss = None

try:
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = r"D:\test\tesseract.exe"
except ImportError:
    pytesseract = None

from rapidfuzz import process as fuzz_process

import config

_DATA = Path(__file__).parent / "data"
_sct = None


def _get_sct():
    global _sct
    if _sct is None and mss is not None:
        _sct = mss.mss()
    return _sct


def grab_region(x: int, y: int, w: int, h: int) -> np.ndarray | None:
    sct = _get_sct()
    if sct is None:
        return None
    monitor = {"left": x, "top": y, "width": w, "height": h}
    img = np.array(sct.grab(monitor))
    return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)


def grab_full_screen() -> np.ndarray | None:
    sct = _get_sct()
    if sct is None:
        return None
    mon = sct.monitors[config.SCREENSHOT_MONITOR]
    img = np.array(sct.grab(mon))
    return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)


def _preprocess_for_ocr(img: np.ndarray) -> list[np.ndarray]:
    """Return multiple preprocessed versions for better OCR accuracy."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    scaled = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)

    results = []

    _, thresh_hi = cv2.threshold(scaled, 180, 255, cv2.THRESH_BINARY)
    results.append(thresh_hi)

    _, thresh_lo = cv2.threshold(scaled, 140, 255, cv2.THRESH_BINARY)
    results.append(thresh_lo)

    adaptive = cv2.adaptiveThreshold(
        scaled, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 4
    )
    results.append(adaptive)

    inverted = cv2.bitwise_not(scaled)
    _, thresh_inv = cv2.threshold(inverted, 120, 255, cv2.THRESH_BINARY)
    results.append(thresh_inv)

    return results


def _preprocess_single(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    scaled = cv2.resize(gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    _, thresh = cv2.threshold(scaled, 180, 255, cv2.THRESH_BINARY)
    return thresh


def ocr_text(img: np.ndarray) -> str:
    if pytesseract is None:
        return ""
    try:
        variants = _preprocess_for_ocr(img)
        custom_config = r"--oem 3 --psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz' "
        best = ""
        for processed in variants:
            pil_img = Image.fromarray(processed)
            text = pytesseract.image_to_string(pil_img, config=custom_config).strip()
            if len(text) > len(best):
                best = text
        return best
    except Exception:
        return ""


def ocr_number(img: np.ndarray) -> int | None:
    if pytesseract is None:
        return None
    try:
        processed = _preprocess_single(img)
        pil_img = Image.fromarray(processed)
        custom_config = r"--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789"
        text = pytesseract.image_to_string(pil_img, config=custom_config).strip()
        return int(text)
    except Exception:
        return None


def detect_shop_open() -> bool:
    """Check if the shop is visible by sampling the shop area background."""
    img = grab_region(380, 870, 800, 20)
    if img is None:
        return False
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mean_val = np.mean(gray)
    return mean_val > 30 and mean_val < 200


class ShopReader:
    def __init__(self, champion_names: list[str]):
        self.champion_names = champion_names
        self._last_read = 0.0
        self._cached: list[str | None] = [None] * 5
        self._confidence: list[float] = [0.0] * 5

    def read_shop(self, force: bool = False) -> list[str | None]:
        now = time.time() * 1000
        if not force and (now - self._last_read) < config.OCR_COOLDOWN_MS:
            return self._cached

        results: list[str | None] = []
        confidences: list[float] = []
        for region in config.SHOP_NAME_REGIONS:
            img = grab_region(*region)
            if img is None:
                results.append(None)
                confidences.append(0.0)
                continue
            raw = ocr_text(img)
            if not raw:
                results.append(None)
                confidences.append(0.0)
                continue
            match = fuzz_process.extractOne(
                raw, self.champion_names, score_cutoff=50
            )
            if match:
                results.append(match[0])
                confidences.append(match[1])
            else:
                results.append(None)
                confidences.append(0.0)

        self._cached = results
        self._confidence = confidences
        self._last_read = now
        return results

    def shop_confidence(self) -> list[float]:
        return self._confidence

    def read_gold(self) -> int | None:
        img = grab_region(*config.GOLD_REGION)
        if img is None:
            return None
        return ocr_number(img)

    def read_level(self) -> int | None:
        img = grab_region(*config.LEVEL_REGION)
        if img is None:
            return None
        return ocr_number(img)

    def read_stage(self) -> str:
        img = grab_region(*config.STAGE_REGION)
        if img is None:
            return "?"
        if pytesseract is None:
            return "?"
        try:
            processed = _preprocess_single(img)
            pil_img = Image.fromarray(processed)
            cfg = r"--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789-"
            return pytesseract.image_to_string(pil_img, config=cfg).strip() or "?"
        except Exception:
            return "?"
