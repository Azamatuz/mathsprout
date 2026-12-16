"""Province outcome labels: real skills, real codes, nothing we can't stand behind."""
import pytest

from practice import curriculum
from practice.skills import get_skill

pytestmark = pytest.mark.django_db

# The official outcome codes of Saskatchewan Mathematics 7 (curriculum.gov.sk.ca, Dec 2026).
OFFICIAL_SK = {f"N7.{i}" for i in range(1, 7)} | {f"P7.{i}" for i in range(1, 5)} \
    | {f"SS7.{i}" for i in range(1, 6)} | {f"SP7.{i}" for i in range(1, 4)}

SK = curriculum.OUTCOMES["SK"]


def test_only_checked_provinces_have_codes():
    # Add a province only after checking every code against its official curriculum page.
    assert set(curriculum.OUTCOMES) == {"SK"}
    assert SK["source_url"].startswith("https://curriculum.gov.sk.ca/")


def test_every_label_is_an_official_code_on_a_real_skill():
    for skill_id, code in SK["skills"].items():
        assert get_skill(skill_id) is not None, skill_id
        assert code in OFFICIAL_SK and code in SK["outcomes"], code


def test_the_verified_saskatchewan_mapping_is_unchanged():
    assert SK["skills"] == {
        "g5.dec.addsub": "N7.2", "g5.dec.mul": "N7.2", "g7.frac.to.dec": "N7.3",
        "g6.percent.of": "N7.4", "g5.frac.addsub.unlike": "N7.5", "g7.int.addsub": "N7.6",
        "g7.linear.table": "P7.1", "g7.circles": "SS7.1", "g7.stats.central": "SP7.1",
    }


def test_each_strand_is_covered():
    strands = {curriculum.strand_of("SK", c) for c in SK["skills"].values()}
    assert strands == {"Number", "Patterns and Relations", "Shape and Space", "Statistics and Probability"}


def test_topics_saskatchewan_teaches_later_are_not_labelled_grade_7():
    for skill_id in ("g7.int.muldiv", "g7.eq.twostep", "g7.rational.ops", "g7.eq.onestep"):
        assert curriculum.label("SK", skill_id) is None
        assert curriculum.outcomes_for(skill_id) == {}


def test_unknown_province_has_no_labels():
    assert curriculum.label("MB", "g7.circles") is None


def test_skills_api_carries_outcomes_by_province(client):
    data = client.get("/api/skills?grade=7&country=CA").json()
    skills = {s["id"]: s for strand in data["grades"][0]["strands"] for s in strand["skills"]}
    assert skills["g7.circles"]["outcomes"] == {"SK": {
        "code": "SS7.1", "strand": "Shape and Space", "outcome": "Circles: circumference and central angles"}}
    assert skills["g7.int.muldiv"]["outcomes"] == {}
    assert "sk" not in skills["g7.circles"]
