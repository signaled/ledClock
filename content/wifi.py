"""Wi-Fi 상태 콘텐츠 모듈 — 연결 여부·신호 세기를 읽어 픽셀 아이콘으로 그린다."""

import sys
import time
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from content.weather_icons import _add_shadow

# 7x5 픽셀 아이콘. 3=바깥 호, 2=안쪽 호, 1=점
_ICON_ROWS = [
    ".33333.",
    "3.....3",
    "..222..",
    ".......",
    "...1...",
]

# 끊김 표시용 X (오른쪽 아래 3x3)
_X_PIXELS = [(4, 2), (6, 2), (5, 3), (4, 4), (6, 4)]

_COLOR_ON = (255, 255, 255, 255)
_COLOR_OFF = (90, 90, 105, 255)
_COLOR_X = (255, 70, 70, 255)

_SYS_NET = Path("/sys/class/net")
_PROC_WIRELESS = Path("/proc/net/wireless")


@dataclass(frozen=True)
class WifiStatus:
    """Wi-Fi 상태."""
    connected: bool
    level: int  # 신호 세기 0~3 (끊김이면 0)


def signal_to_level(dbm: float) -> int:
    """신호 세기(dBm)를 1~3 단계로 바꾼다."""
    if dbm >= -60:
        return 3
    if dbm >= -70:
        return 2
    return 1


def parse_proc_wireless(text: str, iface: str) -> float | None:
    """/proc/net/wireless 내용에서 해당 인터페이스의 신호 세기(dBm)를 찾는다."""
    for line in text.splitlines():
        name, sep, rest = line.partition(":")
        if not sep or name.strip() != iface:
            continue
        fields = rest.split()
        if len(fields) < 3:
            return None
        try:
            return float(fields[2].rstrip("."))
        except ValueError:
            return None
    return None


def _find_wireless_iface() -> str | None:
    """무선 인터페이스 이름을 찾는다 (없으면 None)."""
    try:
        for path in sorted(_SYS_NET.iterdir()):
            if (path / "wireless").exists():
                return path.name
    except OSError:
        pass
    return None


def read_wifi_status() -> WifiStatus | None:
    """현재 Wi-Fi 상태를 읽는다. 알 수 없는 환경(Linux 외, 무선 장치 없음)이면 None."""
    if not sys.platform.startswith("linux"):
        return None
    iface = _find_wireless_iface()
    if iface is None:
        return None
    try:
        state = (_SYS_NET / iface / "operstate").read_text().strip()
    except OSError:
        return WifiStatus(connected=False, level=0)
    if state != "up":
        return WifiStatus(connected=False, level=0)
    try:
        dbm = parse_proc_wireless(_PROC_WIRELESS.read_text(), iface)
    except OSError:
        dbm = None
    # 연결은 됐지만 신호 값을 못 읽으면 가장 약한 단계로 표시
    return WifiStatus(connected=True, level=signal_to_level(dbm) if dbm is not None else 1)


class WifiMonitor:
    """Wi-Fi 상태를 일정 간격으로만 다시 읽는다."""

    def __init__(self, interval_sec: float = 5.0):
        self._interval = interval_sec
        self._last_read: float | None = None
        self._status: WifiStatus | None = None

    def get_status(self) -> WifiStatus | None:
        now = time.monotonic()
        if self._last_read is None or now - self._last_read >= self._interval:
            self._status = read_wifi_status()
            self._last_read = now
        return self._status


_icon_cache: dict[WifiStatus, Image.Image] = {}


def get_wifi_icon(status: WifiStatus | None) -> Image.Image | None:
    """상태에 맞는 Wi-Fi 아이콘을 반환한다. 상태를 모르면 None (그리지 않음)."""
    if status is None:
        return None
    if status not in _icon_cache:
        _icon_cache[status] = _render_icon(status)
    return _icon_cache[status]


def render_level_icon(rows: list[str], level: int, color_on: tuple,
                      x_pixels: list[tuple[int, int]] | None = None) -> Image.Image:
    """단계별 픽셀 아이콘을 그린다. rows의 숫자가 level 이하면 켜고, 아니면 회색.

    x_pixels를 주면 끊김 표시(빨간 X)를 덧그린다.
    """
    img = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            img.putpixel((x, y), color_on if int(ch) <= level else _COLOR_OFF)
    for xy in x_pixels or []:
        img.putpixel(xy, _COLOR_X)
    return _add_shadow(img)


def _render_icon(status: WifiStatus) -> Image.Image:
    if not status.connected:
        return render_level_icon(_ICON_ROWS, 0, _COLOR_ON, _X_PIXELS)
    return render_level_icon(_ICON_ROWS, status.level, _COLOR_ON)
