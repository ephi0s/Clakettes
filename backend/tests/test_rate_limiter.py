from concurrent.futures import ThreadPoolExecutor

from app.rate_limiter import RateLimiter


def test_concurrent_checks_do_not_exceed_limit(tmp_path):
    limiter = RateLimiter(db_path=str(tmp_path / "limits.db"))

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: limiter.check("key", 5, 60), range(30)))

    assert sum(results) == 5
