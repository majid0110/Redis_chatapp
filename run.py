"""
run.py — Command-line interface for the Study Group Notice Board.

Usage:
    python run.py
"""

import sys
from datetime import datetime
import board

DEFAULT_N = 30


# ── display helpers ───────────────────────────────────────────────────────────

def ts(unix: int) -> str:
    return datetime.fromtimestamp(unix).strftime("%d-%b %H:%M")


def show_msg(m: dict) -> None:
    print(f"  [{ts(m['ts'])}]  {m['member']:>12}  ▸  {m['body']}")


def ask(prompt: str) -> str:
    return input(f"  {prompt}: ").strip()


def banner(title: str) -> None:
    print(f"\n{'─'*50}")
    print(f"  {title}")
    print(f"{'─'*50}")


# ── actions ───────────────────────────────────────────────────────────────────

def do_list_members(r):
    members = board.all_members(r)
    print(f"\n  Registered members ({len(members)}): "
          f"{', '.join(members) if members else '(none)'}")


def do_list_groups(r):
    groups = board.all_groups(r)
    if not groups:
        print("\n  No groups yet.")
        return
    print(f"\n  Study groups ({len(groups)}):")
    for g in groups:
        info = board.group_info(r, g)
        count = board.feed_count(r, g)
        print(f"    • {g:<18} topic={info.get('topic','?'):<20} messages={count}")


def do_register(r):
    name    = ask("username (one word)")
    display = ask("display name (press Enter to skip)")
    ok = board.register(r, name, display)
    print(f"\n  {'Registered' if ok else 'Already exists'}: {name}")


def do_create_group(r):
    name  = ask("group name (one word)")
    topic = ask("topic / subject")
    ok = board.create_group(r, name, topic)
    print(f"\n  {'Created' if ok else 'Already exists'}: {name}")


def do_enroll(r):
    name  = ask("your username")
    group = ask("group to join")
    ok = board.enroll(r, name, group)
    print(f"\n  {name} {'enrolled in' if ok else 'was already in'} #{group}")


def do_group_members(r):
    group = ask("group name")
    members = board.group_members(r, group)
    print(f"\n  Members of #{group}: "
          f"{', '.join(members) if members else '(none)'}")


def do_post(r):
    group = ask("group")
    name  = ask("your username")
    body  = ask("message")
    mid   = board.post(r, group, name, body)
    total = board.feed_count(r, group)
    print(f"\n  Posted (id={mid}). #{group} now has {total} message(s).")


def do_recent(r):
    group   = ask("group")
    n_raw   = ask(f"how many messages (blank = {DEFAULT_N})")
    n       = int(n_raw) if n_raw else DEFAULT_N
    msgs    = board.recent_messages(r, group, n)
    if not msgs:
        print(f"\n  No messages in #{group} yet.")
        return
    banner(f"Last {len(msgs)} message(s) in #{group}")
    for m in msgs:
        show_msg(m)


def do_new_since(r):
    group   = ask("group")
    last_id = ask("last seen message ID (paste from a previous listing)")
    msgs    = board.messages_since(r, group, last_id)
    if not msgs:
        print("\n  No new messages since that ID.")
        return
    banner(f"New messages in #{group} since {last_id}")
    for m in msgs:
        show_msg(m)


def do_live(r):
    group = ask("group to watch live")
    banner(f"Live feed for #{group} — Ctrl-C to stop")
    try:
        for m in board.live_feed(r, group):
            show_msg(m)
    except KeyboardInterrupt:
        print("\n  ── stopped ──")


def do_pin(r):
    group = ask("group")
    text  = ask("announcement text")
    board.pin_announcement(r, group, text)
    print(f"\n  Pinned to #{group}.")


def do_pinned(r):
    group = ask("group")
    items = board.pinned_announcements(r, group)
    if not items:
        print(f"\n  No pinned announcements for #{group}.")
        return
    banner(f"Pinned announcements — #{group}")
    for i, item in enumerate(items, 1):
        print(f"  {i}. {item}")


def do_set_expiry(r):
    group   = ask("group")
    seconds = int(ask("expire feed after how many seconds"))
    board.expire_feed(r, group, seconds)
    ttl = board.feed_ttl(r, group)
    print(f"\n  Feed for #{group} will expire in {ttl}s.")


# ── menu ──────────────────────────────────────────────────────────────────────

MENU = [
    ("List all members",           do_list_members),
    ("List all groups",            do_list_groups),
    ("List members of a group",    do_group_members),
    ("Register a member",          do_register),
    ("Create a study group",       do_create_group),
    ("Enroll in a group",          do_enroll),
    ("Post a message",             do_post),
    ("Read recent messages",       do_recent),
    ("Read new messages (by ID)",  do_new_since),
    ("Watch live feed",            do_live),
    ("Pin an announcement",        do_pin),
    ("View pinned announcements",  do_pinned),
    ("Set feed expiry (TTL)",      do_set_expiry),
]


def run_menu(r):
    while True:
        print("\n\n  ╔══════════════════════════════════╗")
        print("  ║   Study Group Notice Board       ║")
        print("  ╚══════════════════════════════════╝")
        for i, (label, _) in enumerate(MENU, 1):
            print(f"  {i:>2})  {label}")
        print("   0)  Quit")

        choice = input("\n  › ").strip()
        if choice in ("0", "q", "quit", "exit"):
            print("\n  Goodbye!\n")
            return
        try:
            n = int(choice)
        except ValueError:
            print(f"\n  Unknown option: {choice!r}")
            continue
        if not 1 <= n <= len(MENU):
            print(f"\n  Unknown option: {choice!r}")
            continue

        _, action = MENU[n - 1]
        try:
            action(r)
        except ValueError as exc:
            print(f"\n  Error: {exc}")
        except KeyboardInterrupt:
            print()


# ── entry point ───────────────────────────────────────────────────────────────

def main():
    r = board.connect()
    try:
        r.ping()
    except Exception as exc:
        print(f"Cannot reach Redis at localhost:6379\n  {exc}", file=sys.stderr)
        sys.exit(1)
    try:
        run_menu(r)
    except (EOFError, KeyboardInterrupt):
        print("\n  Goodbye!\n")


if __name__ == "__main__":
    main()
