# MissUCall

Never miss a call home.

An app that gets people to actually talk to the family and friends they care about. It rings them for you. If you are both free, it connects you and the AI leaves. If you are not, an AI companion keeps them company, takes a message, and sends you a recap so your next call is easy.

Built for the Sarvam Year-End Hackathon, "Call Family More" track.

**Status:** early setup. There is nothing to try yet. See [PROGRESS.md](PROGRESS.md) and the [plan](docs/plan.md).

## Setup

Needs Node 24+, pnpm, Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env          # then add your keys

cd web && pnpm install && pnpm dev
cd backend && uv sync && uv run pytest
```
