"""Wi-Fi 상태 모듈 테스트 — 신호 파싱, 단계 변환, 아이콘 렌더링."""

from content.wifi import (
    WifiStatus, get_wifi_icon, parse_proc_wireless, signal_to_level,
)

_PROC_SAMPLE = """\
Inter-| sta-|   Quality        |   Discarded packets               | Missed | WE
 face | tus | link level noise |  nwid  crypt   frag  retry   misc | beacon | 22
 wlan0: 0000   58.  -52.  -256        0      0      0      0      0        0
"""


def test_parse_proc_wireless():
    assert parse_proc_wireless(_PROC_SAMPLE, "wlan0") == -52.0
    assert parse_proc_wireless(_PROC_SAMPLE, "wlan1") is None
    # 연결이 끊기면 인터페이스 줄 자체가 없다
    assert parse_proc_wireless(_PROC_SAMPLE.splitlines()[0], "wlan0") is None


def test_signal_to_level():
    assert signal_to_level(-45) == 3
    assert signal_to_level(-60) == 3
    assert signal_to_level(-65) == 2
    assert signal_to_level(-70) == 2
    assert signal_to_level(-85) == 1


def _colors(img):
    return {img.getpixel((x, y)) for x in range(img.width) for y in range(img.height)}


def test_icon():
    assert get_wifi_icon(None) is None
    full = get_wifi_icon(WifiStatus(connected=True, level=3))
    weak = get_wifi_icon(WifiStatus(connected=True, level=1))
    off = get_wifi_icon(WifiStatus(connected=False, level=0))
    assert full.size == (8, 6)  # 7x5 + 그림자 1px
    red = (255, 70, 70, 255)
    dim = (90, 90, 105, 255)
    white = (255, 255, 255, 255)
    assert dim not in _colors(full) and red not in _colors(full)
    assert dim in _colors(weak) and white in _colors(weak)
    assert red in _colors(off) and white not in _colors(off)


if __name__ == "__main__":
    test_parse_proc_wireless()
    test_signal_to_level()
    test_icon()
    print("OK")
