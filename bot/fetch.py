import json
import logging
import time

TRIES = 3


class Blocked(Exception):
    """Site bizi reddetti ya da veri yerine başka bir sayfa gönderdi."""


class Missing(RuntimeError):
    """Adres artık yok (404)."""


OPTIONS = {"impersonate": "chrome", "stealthy_headers": True, "timeout": 60, "retries": 1}


def ask(http, url, **kw):
    logging.getLogger("scrapling").setLevel(logging.WARNING)
    r = (http.post if "json" in kw or "data" in kw else http.get)(url, **OPTIONS, **kw)
    body = r.body
    return r.status, body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)


def scrapling_send(url, **kw):
    from scrapling.fetchers import Fetcher

    return ask(Fetcher, url, **kw)


def session_send():
    """Çerezleri istekler arasında tutar. Sitede yapılan bir seçim (para birimi) sonraki sayfalarda da geçerli kalır."""
    from scrapling.fetchers import FetcherSession

    http = FetcherSession().__enter__()
    return lambda url, **kw: ask(http, url, **kw)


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
        raise (Missing if error == "HTTP 404" else RuntimeError)(f"{error}: {url}")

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
