"""Request-local, provider-reported generation usage; never estimate from text."""

from contextlib import aclosing, contextmanager
from contextvars import ContextVar

_ledger = ContextVar("token_usage_ledger", default=None)
_call = ContextVar("token_usage_call", default=None)


def normalize_usage(value):
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    if not isinstance(value, dict):
        return None
    incoming = value.get("input_tokens", value.get("prompt_tokens"))
    outgoing = value.get("output_tokens", value.get("completion_tokens"))
    if any(type(n) is not int or n < 0 for n in (incoming, outgoing)):
        return None
    total = value.get("total_tokens", incoming + outgoing)
    if type(total) is not int or total < 0:
        return None
    return {"input_tokens": incoming, "output_tokens": outgoing, "total_tokens": total}


class UsageLedger:
    def __init__(self, on_update=None):
        self.calls = []
        self.on_update = on_update

    def summary(self, since=0):
        calls = self.calls[since:]
        reported = [c["usage"] for c in calls if c["usage"] is not None]
        return {
            **{
                key: sum(u[key] for u in reported)
                for key in ("input_tokens", "output_tokens", "total_tokens")
            },
            "calls": len(calls),
            "reported_calls": len(reported),
            "complete": len(reported) == len(calls)
            and all(c["finished"] for c in calls),
        }

    def publish(self):
        if self.on_update:
            self.on_update(self.summary())


@contextmanager
def usage_scope(ledger):
    token = _ledger.set(ledger)
    try:
        yield ledger
    finally:
        _ledger.reset(token)


async def usage_stream(stream, ledger):
    with usage_scope(ledger):
        async with aclosing(stream):
            async for item in stream:
                yield item


@contextmanager
def model_call(*, bind=True):
    ledger = _ledger.get()
    call = {"usage": None, "finished": False}
    token = _call.set(call) if bind else None
    if ledger:
        ledger.calls.append(call)
        ledger.publish()
    try:
        yield call
        call["finished"] = True
    finally:
        if ledger:
            ledger.publish()
        if token is not None:
            _call.reset(token)


def record_usage(value, *, call=None):
    call = call if call is not None else _call.get()
    usage = normalize_usage(value)
    if call is not None and usage is not None:
        # Streaming chunks can repeat a cumulative snapshot. Replace, never add.
        call["usage"] = usage
        ledger = _ledger.get()
        if ledger:
            ledger.publish()


def _unsupported_options(exc):
    body = getattr(exc, "body", None)
    error = body.get("error", body) if isinstance(body, dict) else {}
    return isinstance(error, dict) and error.get("param") in (
        "stream_options",
        "stream_options.include_usage",
    )


def chat_stream(client, **kwargs):
    from openai import BadRequestError

    try:
        return client.chat.completions.create(
            **kwargs, stream_options={"include_usage": True}
        )
    except BadRequestError as exc:
        if not _unsupported_options(exc):
            raise
        return client.chat.completions.create(**kwargs)


async def async_chat_stream(client, **kwargs):
    from openai import BadRequestError

    try:
        return await client.chat.completions.create(
            **kwargs, stream_options={"include_usage": True}
        )
    except BadRequestError as exc:
        if not _unsupported_options(exc):
            raise
        return await client.chat.completions.create(**kwargs)
