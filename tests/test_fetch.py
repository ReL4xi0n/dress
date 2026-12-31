import pytest

from bot.fetch import Blocked, Client, Missing


def make(*replies):
    calls, sleeps = [], []
    queue = list(replies)

    def send(url, **kw):
        calls.append(url)
        reply = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    return Client(send, sleep=sleeps.append), calls, sleeps


def test_403_raises_blocked_without_retry():
    client, calls, _ = make((403, "Access Denied"))
    with pytest.raises(Blocked):
        client.json("https://x/a")
    assert len(calls) == 1


def test_500_retries_three_times_then_raises():
    client, calls, _ = make((500, ""))
    with pytest.raises(RuntimeError):
        client.json("https://x/a")
    assert len(calls) == 3


def test_404_is_missing():
    client, _, _ = make((404, ""))
    with pytest.raises(Missing):
        client.json("https://x/a")


def test_network_error_is_retried():
    client, calls, _ = make(TimeoutError("slow"), (200, '{"a": 1}'))
    assert client.json("https://x/a") == {"a": 1}
    assert len(calls) == 2


def test_challenge_page_with_200_is_blocked():
    client, _, _ = make((200, "<html>bm-verify</html>"))
    with pytest.raises(Blocked):
        client.json("https://x/a")
    with pytest.raises(Blocked):
        client.text("https://x/a", must_contain="__NEXT_DATA__")


def test_waits_between_requests():
    client, _, sleeps = make((200, "{}"))
    client.json("https://x/a")
    client.json("https://x/b")
    assert 1.0 in sleeps
