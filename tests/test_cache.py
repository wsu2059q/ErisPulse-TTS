"""缓存淘汰：条数与总容量双上限的用例"""

from pathlib import Path

from TTS.cache import AudioCache

from fakes import make_config


def make_cache(tmp_path: Path, **cfg) -> AudioCache:
    return AudioCache(make_config(cache_dir=str(tmp_path), **cfg))


def seed(directory: Path, names_and_sizes) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for index, (name, size) in enumerate(names_and_sizes):
        path = directory / name
        path.write_bytes(b"\0" * size)
        # mtime 精度不足以区分快速连续写入：按名字序手工错开
        stamp = 1000000 + index * 10
        import os

        os.utime(path, (stamp, stamp))


def test_prune_by_total_size(tmp_path):
    cache = make_cache(tmp_path, cache_max_files=0, cache_max_mb=1)
    seed(tmp_path, [("old.mp3", 700 * 1024), ("mid.mp3", 200 * 1024), ("new.mp3", 200 * 1024)])
    removed = cache.prune()
    assert removed == 1
    assert (tmp_path / "old.mp3").exists() is False
    assert (tmp_path / "mid.mp3").exists() and (tmp_path / "new.mp3").exists()


def test_prune_keeps_newest_when_over_budget(tmp_path):
    cache = make_cache(tmp_path, cache_max_files=0, cache_max_mb=1)
    seed(tmp_path, [(f"f{i:02d}.mp3", 300 * 1024) for i in range(5)])
    removed = cache.prune()
    assert removed == 2
    remain = sorted(p.name for p in tmp_path.glob("*.mp3"))
    assert remain == ["f02.mp3", "f03.mp3", "f04.mp3"]


def test_prune_combined_limits(tmp_path):
    cache = make_cache(tmp_path, cache_max_files=2, cache_max_mb=1)
    seed(tmp_path, [("a.mp3", 100 * 1024), ("b.mp3", 100 * 1024), ("c.mp3", 900 * 1024)])
    removed = cache.prune()
    # 条数上限淘汰 a；容量上限在剩余 b+c 中再淘汰 b
    assert removed == 2
    assert (tmp_path / "c.mp3").exists() and (tmp_path / "b.mp3").exists() is False


def test_prune_noop_under_limits(tmp_path):
    cache = make_cache(tmp_path, cache_max_files=10, cache_max_mb=100)
    seed(tmp_path, [("a.mp3", 1024)])
    assert cache.prune() == 0
    assert (tmp_path / "a.mp3").exists()


def test_prune_disabled_when_both_zero(tmp_path):
    cache = make_cache(tmp_path, cache_max_files=0, cache_max_mb=0)
    seed(tmp_path, [("a.mp3", 1024), ("b.mp3", 1024)])
    assert cache.prune() == 0
