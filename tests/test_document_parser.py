import os
import pytest
from backend.document.parser import DocumentParser

def test_document_parser_raw_text(tmp_path):
    d = tmp_path / "sample.txt"
    d.write_text("John Doe\nSkills: Python, PyTorch, Docker\nExperience: Senior Software Engineer at TechCorp")
    
    text, tokens = DocumentParser.parse_document(str(d))
    assert "Python" in text
    assert len(tokens) > 0
    first_token = tokens[0]
    assert hasattr(first_token, "x")
    assert hasattr(first_token, "y")
    assert hasattr(first_token, "confidence")
