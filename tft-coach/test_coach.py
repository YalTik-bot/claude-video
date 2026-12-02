"""Tests voor de logica zonder netwerk of echt scherm."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import coach  # noqa: E402


def frame(shop_colors, size=(1920, 1080)):
    """Nep-scherm met 5 winkelslots in het winkelgebied."""
    img = Image.new("RGB", size, (20, 20, 20))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = coach.DEFAULT_SHOP
    w, h = size
    left, top, right, bottom = int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)
    slot = (right - left) // 5
    for i, color in enumerate(shop_colors):
        d.rectangle([left + i * slot, top, left + (i + 1) * slot - 4, bottom], fill=color)
    return img


A = [(200, 40, 40), (40, 200, 40), (40, 40, 200), (220, 220, 60), (200, 60, 200)]
B = [(30, 150, 220), (240, 140, 20), (120, 120, 120), (10, 220, 160), (250, 250, 250)]


def run(watcher, imgs):
    return [watcher.update(coach.signature(i)) for i in imgs]


def test_first_frame_triggers():
    assert run(coach.ShopWatcher(), [frame(A)]) == [True]


def test_same_shop_is_quiet():
    assert run(coach.ShopWatcher(), [frame(A)] * 4) == [True, False, False, False]


def test_roll_triggers_after_settling():
    # na de roll moet de nieuwe winkel 2 polls stabiel zijn
    assert run(coach.ShopWatcher(), [frame(A), frame(A), frame(B), frame(B)]) == [True, False, False, True]


def test_buying_one_champion_does_not_trigger():
    bought = list(A)
    bought[2] = (20, 20, 20)  # één slot leeg
    assert run(coach.ShopWatcher(), [frame(A), frame(bought), frame(bought)]) == [True, False, False]


def test_animation_in_between_waits_for_stable():
    mid = [(100, 100, 100)] * 5
    assert run(coach.ShopWatcher(), [frame(A), frame(mid), frame(B), frame(B)]) == [True, False, False, True]


def test_parse_region():
    assert coach.parse_region("0.1,0.2,0.9,1") == (0.1, 0.2, 0.9, 1.0)


def test_build_request_has_two_images_and_notes():
    req = coach.build_request(frame(A), coach.DEFAULT_SHOP, "mijn notitie", ["oud advies"], "52 gold", "manual")
    content = req["messages"][0]["content"]
    assert [b["type"] for b in content] == ["image", "image", "text"]
    assert "mijn notitie" in req["system"]
    assert "52 gold" in content[2]["text"] and "oud advies" in content[2]["text"]


class _FakeBlock:
    type = "text"

    def __init__(self, text):
        self.text = text


class _FakeResponse:
    stop_reason = "end_turn"
    content = [_FakeBlock("WINKEL: slot 1 KOOP")]


class _FakeClient:
    def __init__(self):
        self.calls = []
        self.beta = self
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _FakeResponse()


def test_ask_sends_expected_request_and_returns_text():
    client = _FakeClient()
    req = coach.build_request(frame(A), coach.DEFAULT_SHOP, "", [], "", "auto")
    assert coach.ask(client, "claude-opus-5-5", req) == "WINKEL: slot 1 KOOP"
    call = client.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"] == {"effort": "low"}
    assert call["fallbacks"] == "default"
    assert "temperature" not in call
