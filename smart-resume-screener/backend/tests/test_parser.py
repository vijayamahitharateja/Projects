import pytest
from backend.app.parser.pdf_parser import (
    clean_extracted_text,
    extract_text_from_file,
    parse_document_text,
    extract_name_from_filename,
    extract_name_from_email,
    extract_email_from_text
)


def test_clean_extracted_text():
    dirty_text = "John Doe\u00a0Software Engineer\r\n\r\n\r\nSkills:\u2022 Python \u2013 FastAPI"
    cleaned = clean_extracted_text(dirty_text)
    assert "John Doe Software Engineer" in cleaned
    assert "• Python - FastAPI" in cleaned
    assert "\r" not in cleaned


def test_extract_text_from_file_txt():
    sample_content = b"Sarah Connor\nsarah@example.com\n5 years experience in React and TypeScript."
    extracted = extract_text_from_file("resume.txt", sample_content)
    assert "Sarah Connor" in extracted
    assert "sarah@example.com" in extracted
    assert "React and TypeScript" in extracted


def test_parse_document_text_candidate_name():
    # Case 1: Simple Name on first line
    text1 = """Alex Chen
Email: alex.chen@example.com | Phone: +1 (555) 234-8901
Senior Backend Engineer with 6+ years experience in Python, FastAPI, Docker, and AWS."""
    parsed1 = parse_document_text(text1)
    assert parsed1["candidate_name"] == "Alex Chen"
    assert parsed1["email"] == "alex.chen@example.com"

    # Case 2: Name with title and pipes
    text2 = """Sarah Connor | Senior Frontend Developer
sarah.connor.ui@example.com
5 years experience in React and TypeScript."""
    parsed2 = parse_document_text(text2)
    assert parsed2["candidate_name"] == "Sarah Connor"

    # Case 3: Resume header before name
    text3 = """CURRICULUM VITAE
David Kim
david.kim@example.com | +1 555 456 7890
Data Scientist with 4.5 years experience."""
    parsed3 = parse_document_text(text3)
    assert parsed3["candidate_name"] == "David Kim"


def test_extract_name_from_filename_and_email():
    assert extract_name_from_filename("alex_chen_senior_backend.pdf") == "Alex Chen"
    assert extract_name_from_filename("sarah_connor_frontend_dev.docx") == "Sarah Connor"
    assert extract_name_from_email("david.kim.ai@example.com") == "David Kim"


def test_extract_email_formats():
    # Standard email
    assert extract_email_from_text("Contact me at john.doe@gmail.com today") == "john.doe@gmail.com"
    # mailto: prefix
    assert extract_email_from_text("mailto:alex.chen@cloudscale.io") == "alex.chen@cloudscale.io"
    # Email: prefix
    assert extract_email_from_text("Email: sarah.connor@cyberdyne.org") == "sarah.connor@cyberdyne.org"
    # Kerned/spaced email from PDF
    assert extract_email_from_text("david . kim @ stanford . edu") == "david.kim@stanford.edu"
    # Obfuscated
    assert extract_email_from_text("elena [at] example [dot] com") == "elena@example.com"
