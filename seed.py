"""
seed.py — Populate the Notice Board with demo data for quick testing.

Wipes the current database, then creates members, groups, enrolments,
messages and pinned announcements.

Run:
    python seed.py
"""

import redis
import board

MEMBERS = [
    ("tariq",   "Tariq Mehmood"),
    ("zubair",  "Zubair Siddiqui"),
    ("nadia",   "Nadia Farooqui"),
    ("hamza",   "Hamza Awan"),
    ("sana",    "Sana Mirza"),
]

GROUPS = [
    ("databases",  "Database Systems & Redis"),
    ("algorithms", "Data Structures & Algorithms"),
    ("projects",   "Final Year Project Discussion"),
]

ENROLMENTS = [
    ("tariq",  "databases"),
    ("zubair", "databases"),
    ("nadia",  "databases"),
    ("hamza",  "algorithms"),
    ("sana",   "algorithms"),
    ("tariq",  "algorithms"),
    ("nadia",  "projects"),
    ("hamza",  "projects"),
    ("sana",   "projects"),
]

MESSAGES = [
    # databases
    ("databases", "tariq",
     "Has everyone finished the Redis Streams part of the assignment?"),
    ("databases", "zubair",
     "Almost done, just need to test the XTRIM logic for history capping."),
    ("databases", "nadia",
     "The XRANGE command is really intuitive once you get the ID format."),
    ("databases", "tariq",
     "Agreed. Make sure to handle the exclusive range with the parenthesis prefix."),
    ("databases", "zubair",
     "Good catch. I forgot that and was getting duplicate messages on every poll."),

    # algorithms
    ("algorithms", "hamza",
     "Are we doing BFS or Dijkstra for the shortest path problem in the lab?"),
    ("algorithms", "sana",
     "Dijkstra, the graph is weighted so BFS alone will not give optimal results."),
    ("algorithms", "tariq",
     "I have a working implementation if anyone wants to compare approaches."),
    ("algorithms", "hamza",
     "Yes please share it in the group after the lab session."),

    # projects
    ("projects", "nadia",
     "We need to finalise our project title before Friday, any suggestions?"),
    ("projects", "hamza",
     "How about a real-time collaborative study planner built on Redis Pub/Sub?"),
    ("projects", "sana",
     "That fits perfectly with what we have been learning this semester."),
    ("projects", "nadia",
     "Agreed, I will draft the proposal tonight and share it tomorrow morning."),
]

PINNED = [
    ("databases",  "Assignment submission deadline: Sunday 11:59 PM. No extensions."),
    ("algorithms", "Lab session moved to Room 204 this week only."),
    ("projects",   "Project title submission due Friday. One title per group."),
]


def main():
    r = board.connect()
    r.flushdb()
    print("Database flushed.\n")

    for name, display in MEMBERS:
        board.register(r, name, display)
    print(f"Registered {len(MEMBERS)} members: {', '.join(m[0] for m in MEMBERS)}")

    for group, topic in GROUPS:
        board.create_group(r, group, topic)
    print(f"Created {len(GROUPS)} groups: {', '.join(g[0] for g in GROUPS)}")

    for name, group in ENROLMENTS:
        board.enroll(r, name, group)
    print(f"Processed {len(ENROLMENTS)} enrolments.")

    for group, name, body in MESSAGES:
        board.post(r, group, name, body)
    print(f"Posted {len(MESSAGES)} messages.")

    for group, text in PINNED:
        board.pin_announcement(r, group, text)
    print(f"Pinned {len(PINNED)} announcements.")

    print("\nDone! Now run:  python run.py")


if __name__ == "__main__":
    main()
