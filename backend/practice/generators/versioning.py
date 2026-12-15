"""Which generator version is building the current sheet.

Sheets are never stored: they are rebuilt from (skill, seed) every time they are
shown, printed or checked. So when a generator changes, sheets made before the
change must still be rebuilt the old way. Each worksheet remembers the version it
was made with; build_problems() sets it here while it runs, and a generator that
changed asks `version()` which behaviour to use.

History:
  1  first release
  2  times tables 0-10: far fewer 0x and 1x facts (about 1 in 12, was about 1 in 3)
  3  four new grade 7 skills (Skill.since = 3); g7 mixed review draws from them only
     on sheets made from v3 on
"""
from contextvars import ContextVar

CURRENT = 3

_version: ContextVar[int] = ContextVar("generator_version", default=CURRENT)


def version() -> int:
    return _version.get()


def building(v: int):
    """Set the version for one build; returns a token for `done`."""
    return _version.set(v)


def done(token) -> None:
    _version.reset(token)
