"""
dashboard.py — Streamlit dashboard for the Study Group Notice Board.

Run:
    streamlit run dashboard.py
"""

from datetime import datetime
import streamlit as st
import board

POLL_SECONDS   = 3
HISTORY_LIMIT  = 50


# ── helpers ───────────────────────────────────────────────────────────────────

@st.cache_resource
def get_redis():
    return board.connect()


def fmt_time(unix: int) -> str:
    return datetime.fromtimestamp(unix).strftime("%d %b, %H:%M")


# ── auto-refreshing message panel ─────────────────────────────────────────────

@st.fragment(run_every=POLL_SECONDS)
def message_panel(r, group: str):
    msgs = board.recent_messages(r, group, HISTORY_LIMIT)
    if not msgs:
        st.info(f"No messages in #{group} yet. Be the first to post!")
        return
    for m in msgs:
        with st.chat_message(m["member"]):
            st.write(m["body"])
            st.caption(f"{m['member']}  ·  {fmt_time(m['ts'])}  ·  id: {m['id']}")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="Study Board",
        page_icon="📋",
        layout="wide",
    )

    r = get_redis()
    try:
        r.ping()
    except Exception as exc:
        st.error(f"Cannot reach Redis at localhost:6379\n\n{exc}")
        st.stop()

    # ── sidebar ──────────────────────────────────────────────────────────────
    with st.sidebar:
        st.title("📋 Study Board")
        st.divider()

        # member selection / creation
        st.subheader("👤 Member")
        members = board.all_members(r)
        member = st.selectbox(
            "Select your account",
            options=members,
            index=0 if members else None,
            placeholder="No members yet",
        )

        with st.expander("Register a new member"):
            new_name    = st.text_input("Username (one word)")
            new_display = st.text_input("Display name")
            if st.button("Register"):
                if new_name.strip():
                    try:
                        ok = board.register(r, new_name, new_display)
                        st.toast(f"{'Registered' if ok else 'Already exists'}: {new_name}")
                        st.rerun()
                    except ValueError as e:
                        st.warning(str(e))

        st.divider()

        # group selection / creation
        st.subheader("📚 Study Group")
        groups = board.all_groups(r)
        group = st.selectbox(
            "Select a group",
            options=groups,
            index=0 if groups else None,
            placeholder="No groups yet",
        )

        with st.expander("Create a new group"):
            new_group = st.text_input("Group name (one word)")
            new_topic = st.text_input("Topic / subject")
            if st.button("Create group"):
                if new_group.strip():
                    try:
                        ok = board.create_group(r, new_group, new_topic)
                        st.toast(f"{'Created' if ok else 'Already exists'}: {new_group}")
                        st.rerun()
                    except ValueError as e:
                        st.warning(str(e))

        st.divider()

        # pinned announcements
        if group:
            st.subheader("📌 Pinned Announcements")
            pinned = board.pinned_announcements(r, group)
            if pinned:
                for item in pinned:
                    st.info(item)
            else:
                st.caption("No pinned announcements.")

            with st.expander("Pin a new announcement"):
                ann_text = st.text_area("Announcement")
                if st.button("Pin"):
                    if ann_text.strip():
                        try:
                            board.pin_announcement(r, group, ann_text)
                            st.toast("Announcement pinned!")
                            st.rerun()
                        except ValueError as e:
                            st.warning(str(e))

    # ── main panel ───────────────────────────────────────────────────────────
    if not member or not group:
        st.title("📋 Study Group Notice Board")
        st.info("Select or create a member and a group in the sidebar to begin.")
        return

    info    = board.group_info(r, group)
    members = board.group_members(r, group)
    enrolled = member in members

    # header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title(f"📚 #{group}")
        st.caption(f"Topic: {info.get('topic', '—')}  ·  "
                   f"Members: {', '.join(members) if members else '(none)'}")
    with col2:
        st.metric("Messages", board.feed_count(r, group))

    st.divider()

    # messages
    message_panel(r, group)

    st.divider()

    # send box or enrol prompt
    if enrolled:
        body = st.chat_input(f"Post to #{group} as {member}")
        if body:
            try:
                board.post(r, group, member, body)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.rerun()
    else:
        st.warning(f"You ({member}) are not enrolled in #{group}.")
        if st.button(f"Enroll in #{group}"):
            try:
                board.enroll(r, member, group)
                st.toast(f"Enrolled in #{group}!")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


if __name__ == "__main__":
    main()
