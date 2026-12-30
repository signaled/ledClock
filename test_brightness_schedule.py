"""시간별 밝기 테스트 — 시간표 조회와 고정 밝기 대체."""

from config import load_config
from scheduler import brightness_for_hour


def test_table_lookup():
    cfg = {"brightness": 50, "brightness_by_hour": list(range(10, 34))}
    assert brightness_for_hour(cfg, 0) == 10
    assert brightness_for_hour(cfg, 13) == 23
    assert brightness_for_hour(cfg, 23) == 33


def test_clamp():
    # 상한 100, 하한 5
    cfg = {"brightness_by_hour": [150] * 8 + [0] * 8 + [5] * 8}
    assert brightness_for_hour(cfg, 0) == 100
    assert brightness_for_hour(cfg, 8) == 5
    assert brightness_for_hour(cfg, 23) == 5


def test_fallback_to_fixed():
    assert brightness_for_hour({"brightness": 70}, 9) == 70
    # 24개가 아니면 시간표를 무시한다
    assert brightness_for_hour({"brightness": 70, "brightness_by_hour": [10, 20]}, 9) == 70
    assert brightness_for_hour({}, 9) == 50


def test_config_json_table():
    table = load_config()["display"]["brightness_by_hour"]
    assert len(table) == 24
    assert all(5 <= v <= 100 for v in table)


if __name__ == "__main__":
    test_table_lookup()
    test_clamp()
    test_fallback_to_fixed()
    test_config_json_table()
    print("OK")
