"""BLE 신호 모듈 테스트 — HCI 출력 파싱, 단계 변환, 아이콘, 배치."""

from PIL import Image

from content.ble_signal import (
    get_ble_icon, parse_hci_handle, parse_hci_rssi, rssi_to_level,
)
from content.wifi import WifiStatus, get_wifi_icon
from renderer.layout import Layout

_CON_SAMPLE = """\
Connections:
\t< LE 0A:06:4B:44:A6:B1 handle 64 state 1 lm CENTRAL
"""


def test_parse_hci_handle():
    assert parse_hci_handle(_CON_SAMPLE, "0a:06:4b:44:a6:b1") == 64
    assert parse_hci_handle(_CON_SAMPLE, "11:22:33:44:55:66") is None
    assert parse_hci_handle("Connections:\n", "0A:06:4B:44:A6:B1") is None


def test_parse_hci_rssi():
    out = "< HCI Command: ogf 0x05, ocf 0x0005, plen 2\n  40 00 \n> HCI Event: 0x0e plen 7\n  01 05 14 00 40 00 C6 \n"
    assert parse_hci_rssi(out) == -58
    assert parse_hci_rssi("  01 05 14 00 40 00 D1 \n") == -47
    # 상태 코드가 0이 아니면(연결 없음 등) 실패
    assert parse_hci_rssi("  01 05 14 02 40 00 00 \n") is None
    assert parse_hci_rssi("") is None
    assert parse_hci_rssi("sudo: a password is required\n") is None


def test_rssi_to_level():
    assert rssi_to_level(-50) == 3
    assert rssi_to_level(-65) == 3
    assert rssi_to_level(-75) == 2
    assert rssi_to_level(-80) == 2
    assert rssi_to_level(-90) == 1


def test_icon():
    assert get_ble_icon(None) is None
    assert get_ble_icon(3).size == (6, 6)  # 5x5 + 그림자 1px
    white = (255, 255, 255, 255)
    dim = (90, 90, 105, 255)
    def colors(img):
        return {img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)}
    assert dim not in colors(get_ble_icon(3))
    assert dim in colors(get_ble_icon(1)) and white in colors(get_ble_icon(1))


def test_layout_ble_above_wifi():
    blank = Image.new("RGBA", (10, 8), (0, 0, 0, 0))
    wifi = get_wifi_icon(WifiStatus(True, 3))
    ble = get_ble_icon(3)
    overlays = Layout().compose(
        background=blank, ampm=blank, time=blank, date=blank,
        weather_icon=blank, temp=blank, wifi=wifi, ble=ble,
    )
    pos = {id(img): xy for img, xy in overlays}
    wx, wy = pos[id(wifi)]
    bx, by = pos[id(ble)]
    assert wy + wifi.height == 63
    assert bx == wx and by + ble.height == wy - 1


if __name__ == "__main__":
    test_parse_hci_handle()
    test_parse_hci_rssi()
    test_rssi_to_level()
    test_icon()
    test_layout_ble_above_wifi()
    print("OK")
