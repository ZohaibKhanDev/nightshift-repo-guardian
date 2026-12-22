import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from guardian import audit

def test_healthy_repo_scores_high():
    repo = {"description": "x", "topics": ["android"], "license": {"key": "mit"},
            "open_issues_count": 0, "pushed_at": "2026-12-20T00:00:00Z", "stargazers_count": 5}
    score, findings = audit(repo)
    assert score == 100 and findings == []

def test_missing_fields_deduct():
    score, findings = audit({})
    assert score < 60 and "missing description" in findings
