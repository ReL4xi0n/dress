import json
import logging
import time

TRIES = 3


class Blocked(Exception):
    """Site bizi reddetti ya da veri yerine başka bir sayfa gönderdi."""


def scrapling_send(url, **kw):
    from scrapling.fetchers import Fetcher

    logging.getLogger("scrapling").setLevel(logging.WARNING)
    method = Fetcher.post if "json" in kw else Fetcher.get
    r = method(url, impersonate="chrome", stealthy_headers=True, timeout=30, retries=1, **kw)
    body = r.body
    return r.status, body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)


class Client:
    def __init__(self, send=scrapling_send, delay=1.0, sleep=time.sleep):
        self.send, self.delay, self.sleep = send, delay, sleep
        self.started = False

    def _get(self, url, **kw):
        error = None
        for attempt in range(TRIES):
            if self.started:
                self.sleep(self.delay * (1 + 4 * attempt))
            self.started = True
            try:
                status, body = self.send(url, **kw)
            except Exception as e:
                error = repr(e)
                continue
            if status == 200:
                return body
            if status in (401, 403, 429):
                raise Blocked(f"{status} {url}")
            error = f"HTTP {status}"
        raise RuntimeError(f"{error}: {url}")

    def text(self, url, must_contain, **kw):
        body = self._get(url, **kw)
        if must_contain not in body:
            raise Blocked(f"beklenen içerik yok: {url}")
        return body

    def json(self, url, **kw):
        body = self._get(url, **kw)
        try:
            return json.loads(body)
        except ValueError:
            raise Blocked(f"JSON değil: {url}") from None
