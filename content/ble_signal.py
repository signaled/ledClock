"""BLE 신호 세기 콘텐츠 모듈 — 디스플레이와의 연결 신호(RSSI)를 읽어 막대 아이콘으로 그린다."""

import asyncio
import logging
import sys
import time

from PIL import Image

from content.wifi import render_level_icon

logger = logging.getLogger(__name__)

# 5x5 픽셀 막대 아이콘. 숫자가 단계 (1=왼쪽 짧은 막대 … 3=오른쪽 긴 막대)
_ICON_ROWS = [
    "....3",
    "....3",
    "..2.3",
    "..2.3",
    "1.2.3",
]

_COLOR_ON = (255, 255, 255, 255)


def rssi_to_level(dbm: int) -> int:
    """신호 세기(dBm)를 1~3 단계로 바꾼다."""
    if dbm >= -65:
        return 3
    if dbm >= -80:
        return 2
    return 1


def parse_hci_handle(text: str, address: str) -> int | None:
    """`hcitool con` 출력에서 해당 주소의 연결 핸들을 찾는다."""
    for line in text.splitlines():
        parts = line.split()
        if address.upper() in (p.upper() for p in parts) and "handle" in parts:
            try:
                return int(parts[parts.index("handle") + 1])
            except (IndexError, ValueError):
                return None
    return None


def parse_hci_rssi(text: str) -> int | None:
    """HCI Read RSSI 응답(예: `01 05 14 00 40 00 C6`)에서 RSSI(dBm)를 꺼낸다."""
    lines = [ln.split() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return None
    try:
        data = [int(b, 16) for b in lines[-1]]
    except ValueError:
        return None
    # [명령수, opcode(2), 상태, 핸들(2), RSSI]
    if len(data) != 7 or data[1:3] != [0x05, 0x14] or data[3] != 0:
        return None
    return data[6] - 256 if data[6] > 127 else data[6]


async def _run(*cmd: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
    )
    out, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
    return out.decode(errors="replace")


async def read_ble_rssi(address: str) -> int | None:
    """연결 중인 디바이스의 RSSI(dBm)를 읽는다. 읽을 수 없으면 None.

    Linux(BlueZ) 전용. HCI 명령에 root 권한이 필요해 `sudo -n`으로 실행한다.
    """
    if not sys.platform.startswith("linux"):
        return None
    try:
        handle = parse_hci_handle(await _run("hcitool", "con"), address)
        if handle is None:
            return None
        out = await _run(
            "sudo", "-n", "hcitool", "cmd", "0x05", "0x0005",
            f"0x{handle & 0xFF:02x}", f"0x{handle >> 8:02x}",
        )
        return parse_hci_rssi(out)
    except (OSError, asyncio.TimeoutError) as e:
        logger.debug("BLE RSSI 읽기 실패: %s", e)
        return None


class BleSignalMonitor:
    """BLE 신호 단계를 일정 간격으로 백그라운드에서 갱신한다 (메인 루프를 막지 않음)."""

    def __init__(self, address: str, interval_sec: float = 10.0):
        self._address = address
        self._interval = interval_sec
        self._last_read: float | None = None
        self._level: int | None = None
        self._task: asyncio.Task | None = None

    def get_level(self) -> int | None:
        """마지막으로 읽은 신호 단계(1~3)를 반환한다. 모르면 None."""
        now = time.monotonic()
        stale = self._last_read is None or now - self._last_read >= self._interval
        if stale and (self._task is None or self._task.done()):
            self._last_read = now
            self._task = asyncio.create_task(self._refresh())
        return self._level

    async def _refresh(self) -> None:
        rssi = await read_ble_rssi(self._address)
        self._level = rssi_to_level(rssi) if rssi is not None else None


_icon_cache: dict[int, Image.Image] = {}


def get_ble_icon(level: int | None) -> Image.Image | None:
    """신호 단계에 맞는 BLE 아이콘을 반환한다. 단계를 모르면 None (그리지 않음)."""
    if level is None:
        return None
    if level not in _icon_cache:
        _icon_cache[level] = render_level_icon(_ICON_ROWS, level, _COLOR_ON)
    return _icon_cache[level]
