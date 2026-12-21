from app.services.chat_rate_limit_service import ChatRateLimitService


def test_chat_rate_limit_is_shared_across_instances():
    first = ChatRateLimitService(max_messages=1, window_seconds=60)
    second = ChatRateLimitService(max_messages=1, window_seconds=60)
    first.reset()

    assert first.check("worker-a.example", 42) == (True, 0)
    allowed, retry_after = second.check("worker-a.example", 42)
    assert allowed is False
    assert retry_after >= 1
    assert second.snapshot() == [{"node_domain": "worker-a.example", "user_id": 42, "count": 1}]

    assert second.check("worker-b.example", 42) == (True, 0)
    first.reset("worker-a.example", 42)
    assert [entry["node_domain"] for entry in first.snapshot()] == ["worker-b.example"]
    first.reset()
    assert first.snapshot() == []
