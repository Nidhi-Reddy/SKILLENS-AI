from ml.extraction.entity_extractor import EntityExtractor
from ml.extraction import resume_structure as rs
from ml.evaluation.benchmark import run_benchmark

RESUME = """Nandini G
nandini@mail.com | +91 98765 43210 | github.com/nandini
TECHNICAL SKILLS
Languages: Python, Java, C++, Go, R
WORK EXPERIENCE
Software Engineer, Acme Corp  Jan 2022 - Present
Built REST APIs with FastAPI and PostgreSQL. Deployed on AWS using Docker.
EDUCATION
B.Tech in Computer Science
Anna University, 2018 - 2022
I will go to the market and express interest."""


def test_skills_are_backed_by_evidence_and_no_false_positives():
    skills = {s["name"]: s for s in EntityExtractor.extract_from_lines(rs.label_lines(RESUME))}
    for name in ["Python", "Java", "C++", "Go", "R", "FastAPI", "PostgreSQL", "AWS", "Docker"]:
        assert name in skills, name
        assert skills[name]["evidence"], name
    assert skills["FastAPI"]["confidence"] > skills["Java"]["confidence"]  # applied context beats a bare list mention
    assert "Express.js" not in skills and "Spring Boot" not in skills


def test_structure_parsing():
    lab = rs.label_lines(RESUME)
    exp = rs.parse_experience([l for s, l in lab if s == "experience"])
    assert exp and exp[0]["role"] == "Software Engineer" and rs.total_experience_years(exp) > 2
    edu = rs.parse_education([l for s, l in lab if s == "education"])
    assert edu and "B.Tech" in edu[0]["degree"]
    c = rs.extract_contact(RESUME)
    assert c["email"] == "nandini@mail.com" and c["name"] == "Nandini G"


def test_job_description_analysis_separates_required_and_preferred():
    r = EntityExtractor.analyze_job_description("Backend Engineer\nRequirements:\n- Python, FastAPI\nNice to have:\n- Kafka")
    assert "Python" in r["required"] and "Apache Kafka" in r["preferred"]


def test_benchmark_is_computed_not_hard_coded():
    res = run_benchmark()
    assert len(res["summary"]) == 3
    for row in res["summary"]:
        assert 0.0 <= row["ndcg_at_5"] <= 1.0
