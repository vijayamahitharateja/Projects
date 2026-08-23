"""Parser package for resume documents"""
from .pdf_parser import extract_text_from_file, parse_document_text

__all__ = ["extract_text_from_file", "parse_document_text"]
