from pathlib import Path

from photo_batch_renamer.utils.natural_sort import natural_path_key


def test_natural_path_key_orders_embedded_numbers_numerically() -> None:
    names = [Path("ZK10.jpg"), Path("ZK2.jpg"), Path("ZK1.jpg")]
    assert [path.name for path in sorted(names, key=natural_path_key)] == ["ZK1.jpg", "ZK2.jpg", "ZK10.jpg"]
