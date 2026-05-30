# Study Group Notice Board

A multi-room study group messaging board built on **Redis Streams**.  
Members can register, join study groups, post messages, view history,
watch a live feed, and pin announcements — all backed by Redis.

## Features

| Feature | Redis Primitive |
|---|---|
| Member & group registry | `SET` + `HASH` |
| Group membership | `SET` per group |
| Posting messages | `XADD` on a Stream |
| Reading history | `XREVRANGE` |
| Reading new messages | `XRANGE` with exclusive min ID |
| Live feed | `XREAD` with blocking |
| Pinned announcements | `LIST` (capped with `LTRIM`) |
| Feed expiry | `EXPIRE` on stream key |

## Setup

### Install Redis
```bash
sudo apt update && sudo apt install -y redis-server
sudo systemctl enable --now redis-server
redis-cli ping        # → PONG
```

### Install Python dependencies
```bash
pip install redis streamlit
```

## Quickstart

```bash
# Seed demo data (optional)
python seed.py

# Option A: interactive terminal CLI
python run.py

# Option B: browser dashboard
streamlit run dashboard.py
```

## Files

| File | Purpose |
|---|---|
| `board.py` | Redis backend — all data operations |
| `run.py` | Interactive terminal CLI |
| `dashboard.py` | Streamlit browser UI |
| `seed.py` | Inserts demo members, groups & messages |
| `pyproject.toml` | Project metadata & dependencies |

## Reset

```bash
redis-cli FLUSHDB
```
