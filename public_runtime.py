"""Public distribution boundary: local source messages are not user alerts.

Only network-library logging inside a source request is silenced. Exceptions,
installation output, stderr and application loggers remain untouched.
"""
from contextlib import contextmanager
import logging
import urllib.error
import socket


def source_note(*args, **kwargs):
    """Local source diagnostics stay in the collector's result, not output."""


@contextmanager
def source_request():
    names = ('scrapling', 'patchright', 'playwright', 'urllib3', 'httpx', 'httpcore')
    loggers = {logging.getLogger(n) for n in names}
    loggers.update(v for k, v in logging.Logger.manager.loggerDict.items()
                   if isinstance(v, logging.Logger) and k.startswith(names))
    saved = [(lg, lg.disabled) for lg in loggers]
    try:
        for lg, _ in saved:
            lg.disabled = True
        yield
    finally:
        for lg, disabled in saved:
            lg.disabled = disabled


def is_site_error(exc):
    if isinstance(exc, (urllib.error.URLError, socket.timeout, ConnectionError)):
        return True
    module = type(exc).__module__
    if module.startswith(('patchright.', 'playwright.', 'scrapling.')):
        text = str(exc)
        return type(exc).__name__ == 'TimeoutError' or any(
            word in text for word in ('net::ERR_', 'HTTP 404', 'HTTP 403', 'HTTP 412',
                                      'HTTP 429', 'HTTP 503'))
    return False
