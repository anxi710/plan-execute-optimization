"""Use the school's authorized keys in order when the provider confirms a spent quota."""

import os
import shlex
import sys
from contextlib import AsyncExitStack
from pathlib import Path


KEY_NAMES = ("TONGJI_API_KEY", "TONGJI_API_KEY_LX", "TONGJI_API_KEY_XH", "TONGJI_API_KEY_CSX")


def quota_reason(message, code=None):
    if "套餐额度已用尽" in str(message):
        return "套餐额度已用尽"
    if code == "insufficient_quota":
        return code
    return None


def bind_keys(frozen, root):
    env_path = Path(__file__).resolve().parents[3] / ".env"
    connection = frozen.tongji_connection(env_path)
    order_file = root / "provider-key-order.json"
    order = tuple(frozen.read_json(order_file)) if order_file.exists() else KEY_NAMES[:1]
    if not order or order != KEY_NAMES[:len(order)]:
        raise ValueError("Unexpected school credential order in the run directory")
    values = {order[0]: connection["api_key"], **{n: os.environ[n] for n in order[1:] if os.environ.get(n)}}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            name, _, value = line.strip().removeprefix("export ").partition("=")
            name = name.strip()
            if name in order[1:] and name not in values:
                words = shlex.split(value, comments=True)
                if len(words) == 1 and words[0]:
                    values[name] = words[0]
    path = root / "provider-key-switches.json"
    switches = frozen.read_json(path) if path.exists() else []
    active = switches[-1]["to"] if switches else KEY_NAMES[0]

    def next_key(name):
        return next((n for n in order[order.index(name) + 1:] if n in values), None)

    def advance(name, reason, status, model, evidence):
        nonlocal active
        if name != active:
            return
        active = next_key(name)
        switches.append({"at": frozen.utc_now(), "from": name, "to": active, "reason": reason,
                         "http_status": status, "model": model, "evidence": evidence})
        frozen.write_json(path, switches)
        print(f"Provider quota exhausted for {name}. Selected: {active or 'no remaining key'}", flush=True)
        if active:
            os.environ["TONGJI_API_KEY"] = values[active]

    # An earlier process may have used up the last key authorized at its start.
    if switches and active is None:
        last = switches[-1]
        if last["from"] in order and next_key(last["from"]) and quota_reason(last["reason"], last["reason"]):
            active = last["from"]
            advance(active, last["reason"], last["http_status"], last["model"], last["evidence"])

    checks = root / "provider-checks.jsonl"
    if checks.exists():
        for entry in frozen.read_jsonl(checks):
            reason = quota_reason(entry.get("message"), entry.get("provider_code"))
            if reason and entry["key_variable"] == active:
                advance(active, reason, entry.get("http_status"), entry["model"], checks.name)
    if active not in values:
        raise RuntimeError("No configured school key with remaining quota")
    os.environ.update(TONGJI_API_BASE=connection["base_url"], TONGJI_API_KEY=values[active])
    base_client = frozen.AsyncChatClient

    class SchoolQuotaExhausted(RuntimeError):
        pass

    frozen.FATAL_ERRORS.add(SchoolQuotaExhausted.__name__)

    class SchoolClient(AsyncExitStack):
        def __init__(self, **settings):
            super().__init__()
            self.settings = settings
            self.clients = {}

        async def complete(self, **options):
            name = active
            if name is None:
                raise SchoolQuotaExhausted("The authorized school keys have no remaining quota")
            if name not in self.clients:
                client = base_client(**{**self.settings, "api_key": values[name]})
                self.clients[name] = await self.enter_async_context(client)
            try:
                return await self.clients[name].complete(**options)
            except frozen.APIError as error:
                body = error.body if isinstance(error.body, dict) else {}
                info = body.get("error", body)
                reason = quota_reason(info.get("message"), info.get("code")) if isinstance(info, dict) else None
                if reason:
                    advance(name, reason, getattr(error, "status_code", None), options["model"], type(error).__name__)
                    if active is None:
                        frozen.FATAL_ERRORS.add(type(error).__name__)
                # The unanswered request stays in the original trial and consumes its usual budget.
                raise

    frozen.AsyncChatClient = SchoolClient


if __name__ == "__main__":
    root, snapshot, *args = sys.argv[1:]
    sys.path.insert(0, str(Path(snapshot).parent))
    import run as frozen

    bind_keys(frozen, Path(root))
    raise SystemExit(frozen.main(args))
