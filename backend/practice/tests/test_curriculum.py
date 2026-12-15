"""Saskatchewan Grade 7 labels: real skills, real codes, nothing we can't stand behind."""
import pytest

from practice import curriculum
from practice.skills import get_skill

pytestmark = pytest.mark.django_db

# The official outcome codes of Saskatchewan Mathematics 7 (curriculum.gov.sk.ca, Dec 2026).
OFFICIAL = {f"N7.{i}" for i in range(1, 7)} | {f"P7.{i}" for i in range(1, 5)} \
    | {f"SS7.{i}" for i in range(1, 6)} | {f"SP7.{i}" for i in range(1, 4)}


def test_every_label_is_an_official_code_on_a_real_skill():
    for skill_id, code in curriculum.SK_GRADE7.items():
        assert get_skill(skill_id) is not None, skill_id
        assert code in OFFICIAL and code in curriculum.OUTCOMES, code


def test_each_strand_is_covered():
    strands = {curriculum.strand_of(c) for c in curriculum.SK_GRADE7.values()}
    assert strands == {"Number", "Patterns and Relations", "Shape and Space", "Statistics and Probability"}


def test_topics_saskatchewan_teaches_later_are_not_labelled_grade_7():
    for skill_id in ("g7.int.muldiv", "g7.eq.twostep", "g7.rational.ops"):
        assert curriculum.sk_label(skill_id) is None


def test_skills_api_carries_the_label(client):
    data = client.get("/api/skills?grade=7&country=CA").json()
    skills = {s["id"]: s for strand in data["grades"][0]["strands"] for s in strand["skills"]}
    assert skills["g7.circles"]["sk"] == {"code": "SS7.1", "strand": "Shape and Space",
                                          "outcome": "Circles: circumference and central angles"}
    assert skills["g7.int.muldiv"]["sk"] is None
