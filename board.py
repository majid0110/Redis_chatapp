"""
board.py — Redis backend for the Study Group Notice Board.

Data model
----------
  members            SET        all registered member names
  member:<name>      HASH       {joined_at, display_name}
  groups             SET        all group names
  group:<g>:info     HASH       {created_at, topic}
  group:<g>:members  SET        members who joined this group
  group:<g>:feed     STREAM     messages  {member, body, ts}
  group:<g>:pinned   LIST       pinned announcement strings (LPUSH, capped)
"""

import time
import redis

MAX_FEED   = 200   # max messages kept per group stream
MAX_PINNED = 5     # max pinned announcements per group


# ── connection ──────────────────────────────────────────────────────────────

def connect() -> redis.Redis:
    return redis.Redis(
        host="cosmic-effulgent-history-56949.db.redis.io",
        port=13757,
        username="default",
        password="iRJwd5IHFDXUDQnFoAjzyC90ujh8BIqO",
        decode_responses=True,
        ssl=False,
    )


# ── helpers ──────────────────────────────────────────────────────────────────

def _clean(label: str, value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} cannot be blank")
    if any(c.isspace() for c in value):
        raise ValueError(f"{label} must be a single word (no spaces)")
    return value.lower()


# ── members ──────────────────────────────────────────────────────────────────

def register(r: redis.Redis, name: str, display: str = "") -> bool:
    name = _clean("member name", name)
    display = display.strip() or name.capitalize()
    if r.sismember("members", name):
        return False
    r.sadd("members", name)
    r.hset(f"member:{name}", mapping={
        "display_name": display,
        "joined_at":    int(time.time()),
    })
    return True


def all_members(r: redis.Redis) -> list[str]:
    return sorted(r.smembers("members"))


def member_exists(r: redis.Redis, name: str) -> bool:
    return bool(r.sismember("members", name))


def member_info(r: redis.Redis, name: str) -> dict:
    return r.hgetall(f"member:{name}")


# ── groups ───────────────────────────────────────────────────────────────────

def create_group(r: redis.Redis, group: str, topic: str = "") -> bool:
    group = _clean("group name", group)
    if r.sismember("groups", group):
        return False
    r.sadd("groups", group)
    r.hset(f"group:{group}:info", mapping={
        "topic":      topic.strip() or "General",
        "created_at": int(time.time()),
    })
    return True


def all_groups(r: redis.Redis) -> list[str]:
    return sorted(r.smembers("groups"))


def group_exists(r: redis.Redis, group: str) -> bool:
    return bool(r.sismember("groups", group))


def group_info(r: redis.Redis, group: str) -> dict:
    return r.hgetall(f"group:{group}:info")


def enroll(r: redis.Redis, name: str, group: str) -> bool:
    if not member_exists(r, name):
        raise ValueError(f"member not found: {name!r}")
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    return bool(r.sadd(f"group:{group}:members", name))


def group_members(r: redis.Redis, group: str) -> list[str]:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    return sorted(r.smembers(f"group:{group}:members"))


# ── messages (Redis Stream) ───────────────────────────────────────────────────

def post(r: redis.Redis, group: str, name: str, body: str) -> str:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    if not member_exists(r, name):
        raise ValueError(f"member not found: {name!r}")
    if not r.sismember(f"group:{group}:members", name):
        raise ValueError(f"{name!r} is not enrolled in {group!r}")
    body = body.strip()
    if not body:
        raise ValueError("message body cannot be blank")
    return r.xadd(
        f"group:{group}:feed",
        {"member": name, "body": body, "ts": int(time.time())},
        maxlen=MAX_FEED,
        approximate=False,
    )


def feed_count(r: redis.Redis, group: str) -> int:
    return r.xlen(f"group:{group}:feed")


def _parse_entry(entry: tuple) -> dict:
    eid, fields = entry
    return {
        "id":     eid,
        "member": fields.get("member", ""),
        "body":   fields.get("body", ""),
        "ts":     int(fields.get("ts", 0)),
    }


def recent_messages(r: redis.Redis, group: str, n: int = 30) -> list[dict]:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    entries = r.xrevrange(f"group:{group}:feed", count=n)
    return [_parse_entry(e) for e in reversed(entries)]


def messages_since(r: redis.Redis, group: str, last_id: str) -> list[dict]:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    entries = r.xrange(f"group:{group}:feed", min=f"({last_id}")
    return [_parse_entry(e) for e in entries]


def live_feed(r: redis.Redis, group: str, block_ms: int = 1000):
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    key = f"group:{group}:feed"
    last_id = "$"
    while True:
        resp = r.xread({key: last_id}, block=block_ms, count=10)
        if not resp:
            continue
        for _, entries in resp:
            for entry in entries:
                yield _parse_entry(entry)
                last_id = entry[0]


# ── pinned announcements (Redis List, capped) ─────────────────────────────────

def pin_announcement(r: redis.Redis, group: str, text: str) -> None:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    text = text.strip()
    if not text:
        raise ValueError("announcement text cannot be blank")
    key = f"group:{group}:pinned"
    r.lpush(key, f"[{int(time.time())}] {text}")
    r.ltrim(key, 0, MAX_PINNED - 1)


def pinned_announcements(r: redis.Redis, group: str) -> list[str]:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    return r.lrange(f"group:{group}:pinned", 0, -1)


# ── expiry helper ─────────────────────────────────────────────────────────────

def expire_feed(r: redis.Redis, group: str, seconds: int) -> None:
    if not group_exists(r, group):
        raise ValueError(f"group not found: {group!r}")
    r.expire(f"group:{group}:feed", seconds)


def feed_ttl(r: redis.Redis, group: str) -> int:
    return r.ttl(f"group:{group}:feed")
