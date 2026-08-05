"""DOM Sanitizer module to extract clean, structured Markdown from HTML pages."""

import logging
import re
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup, Tag

logger = logging.getLogger(__name__)

# Tags to strip completely
STRIP_TAGS = [
    "script", "style", "noscript", "iframe", "svg", "header", "footer",
    "nav", "form", "button", "input", "select", "textarea", "head"
]

# Class or ID keywords associated with boilerplate/navigation
NOISE_PATTERNS = re.compile(
    r"(navbar|header|footer|sidebar|ad-container|cookie|popup|modal|menu|social-share|banner)",
    re.IGNORECASE
)


def html_table_to_markdown(table: Tag) -> str:
    """Convert an HTML <table> element into a clean Markdown table."""
    rows = table.find_all("tr")
    if not rows:
        return ""

    markdown_rows = []
    
    # Process Header Row
    headers = []
    first_row = rows[0]
    header_cols = first_row.find_all(["th", "td"])
    if header_cols:
        headers = [col.get_text(strip=True).replace("|", "/") for col in header_cols]
    
    if headers:
        markdown_rows.append("| " + " | ".join(headers) + " |")
        markdown_rows.append("| " + " | ".join(["---"] * len(headers)) + " |")
        start_index = 1
    else:
        start_index = 0

    # Process Data Rows
    for row in rows[start_index:]:
        cols = row.find_all(["td", "th"])
        if not cols:
            continue
        cell_texts = [col.get_text(strip=True).replace("|", "/") for col in cols]
        
        # Pad or trim to match headers length if present
        if headers:
            if len(cell_texts) < len(headers):
                cell_texts.extend([""] * (len(headers) - len(cell_texts)))
            elif len(cell_texts) > len(headers):
                cell_texts = cell_texts[:len(headers)]
                
        markdown_rows.append("| " + " | ".join(cell_texts) + " |")

    return "\n".join(markdown_rows) + "\n\n"


def sanitize_html_to_markdown(raw_html: str) -> str:
    """
    Sanitize raw HTML and extract clean Markdown content.
    Removes headers, footers, scripts, styles, and boilerplate noise.
    Preserves HTML tables as Markdown tables.
    """
    if not raw_html:
        return ""

    soup = BeautifulSoup(raw_html, "html.parser")

    # 1. Remove unwanted tags
    for tag_name in STRIP_TAGS:
        for element in soup.find_all(tag_name):
            element.decompose()

    # 2. Remove noise elements by class/id
    for element in soup.find_all(True):
        if not getattr(element, "attrs", None):
            continue
        classes = element.attrs.get("class", [])
        class_str = " ".join(classes) if isinstance(classes, list) else str(classes or "")
        id_str = str(element.attrs.get("id", "") or "")
        
        if NOISE_PATTERNS.search(class_str) or NOISE_PATTERNS.search(id_str):
            # Keep main content if class contains 'main' or 'article'
            if "main" not in class_str.lower() and "article" not in class_str.lower():
                element.decompose()

    # 3. Convert HTML tables to Markdown tables in place
    for table in soup.find_all("table"):
        md_table = html_table_to_markdown(table)
        table.replace_with(soup.new_string(f"\n\n{md_table}\n\n"))

    # 4. Extract headings, paragraphs, lists, and text blocks
    lines = []
    body = soup.find("body") or soup

    for elem in body.find_all(["h1", "h2", "h3", "h4", "p", "div", "section", "article", "ul", "ol"]):
        text = elem.get_text(separator=" ", strip=True)
        if not text or len(text) < 3:
            continue
            
        tag_name = elem.name
        if tag_name == "h1":
            lines.append(f"\n# {text}\n")
        elif tag_name == "h2":
            lines.append(f"\n## {text}\n")
        elif tag_name == "h3":
            lines.append(f"\n### {text}\n")
        elif tag_name == "h4":
            lines.append(f"\n#### {text}\n")
        elif tag_name in ["ul", "ol"]:
            items = elem.find_all("li")
            for item in items:
                item_text = item.get_text(strip=True)
                if item_text:
                    lines.append(f"- {item_text}")
        elif tag_name == "p":
            lines.append(f"\n{text}\n")
        elif tag_name in ["div", "section", "article"] and not elem.find_all(["p", "div", "section", "article", "h1", "h2", "h3", "h4"]):
            lines.append(f"\n{text}\n")

    # Fallback if specific tags yielded no output
    if not lines:
        raw_text = body.get_text(separator="\n", strip=True)
        lines = [raw_text]

    markdown_content = "\n".join(lines)
    # Cleanup consecutive blank lines
    markdown_content = re.sub(r"\n{3,}", "\n\n", markdown_content).strip()
    return markdown_content


def sanitize_document(doc_entry: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize doc_entry containing raw_html and return updated dict with sanitized_markdown.
    """
    raw_html = doc_entry.get("raw_html", "")
    markdown = sanitize_html_to_markdown(raw_html)
    
    sanitized_entry = {**doc_entry, "sanitized_markdown": markdown}
    return sanitized_entry
