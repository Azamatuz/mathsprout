"""Visitors' sample worksheets, without storing anything.

A demo sheet's id is a signed token holding skill + seed + creation time
(and, for a retry, which problems). Problems are rebuilt from it exactly like
a saved sheet, answers are checked on the server as usual, and nothing is
written to the database - so bots and heavy traffic can't fill it up.
The signature stops anyone from editing the token; the answers are still
never inside it.
"""
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.core import signing

from .models import Worksheet
from .worksheets import GENERATOR_VERSION

SALT = "mathsprout.demo-worksheet"   # internal; never change it (it would void open sample sheets)


def make_token(*, skill_id, seed, country, mode=Worksheet.Mode.PRACTICE, num=12,
               indices=None, created: datetime | None = None, version: int = GENERATOR_VERSION) -> str:
    created = created or datetime.now(tz=dt_timezone.utc)
    data = {"k": skill_id, "s": seed, "c": country, "m": mode, "n": num,
            "i": indices, "t": int(created.timestamp()), "v": version}
    return signing.dumps(data, salt=SALT, compress=True)


def load(token: str) -> Worksheet | None:
    """An unsaved Worksheet built from a valid token, else None."""
    try:
        data = signing.loads(token, salt=SALT, max_age=settings.DEMO_TOKEN_MAX_AGE)
    except signing.BadSignature:   # also covers expired tokens
        return None
    ws = Worksheet(skill_id=data["k"], seed=data["s"], country=data["c"], mode=data["m"],
                   num_problems=data["n"], problem_indices=data["i"], generator_version=data["v"])
    if ws.skill is None:
        return None
    ws.created_at = datetime.fromtimestamp(data["t"], tz=dt_timezone.utc)
    ws.public_id = token
    ws.is_demo = True
    return ws
