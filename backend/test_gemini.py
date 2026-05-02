import pytest
from unittest.mock import patch
import gemini

@patch('google.generativeai.GenerativeModel.generate_content')
def test_normal_standup(mock_gen):
    mock_gen.return_value.text = '{"person": "Ravi", "done": ["X"], "doing": ["Y"], "blockers": [], "tasks": [{"title": "X", "status": "todo", "priority": "low", "owner": "Ravi"}], "blocker_suggestions": [], "health_score": 8}'
    res = gemini.extract_standup("Fixed bugs", "Ravi")
    assert len(res["tasks"]) > 0
    assert res["blockers"] == []
    assert res["health_score"] >= 7

@patch('google.generativeai.GenerativeModel.generate_content')
def test_blocker_extraction(mock_gen):
    mock_gen.return_value.text = '{"person": "Ravi", "done": [], "doing": [], "blockers": ["DB", "API"], "tasks": [], "blocker_suggestions": [{"blocker": "DB", "suggestion": "Check logs"}], "health_score": 3}'
    res = gemini.extract_standup("Blocked by DB", "Ravi")
    assert len(res["blockers"]) == 2
    assert len(res["blocker_suggestions"]) > 0

@patch('google.generativeai.GenerativeModel.generate_content')
def test_input_truncation(mock_gen):
    mock_gen.return_value.text = '{}'
    long_text = "a" * 2000
    gemini.extract_standup(long_text, "Ravi")
    args, _ = mock_gen.call_args
    assert len(args[0]) < 1500 # Includes prompt text but original text is capped