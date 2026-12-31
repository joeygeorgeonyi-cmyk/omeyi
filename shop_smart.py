import os, html

def smart_test():
    return "Smart shop is working"

def smart_schema():
    lines = open("app.py", encoding="utf-8", errors="ignore").read().splitlines()
    hits = [f"{i}: {line.strip()}" for i, line in enumerate(lines, 1) if "session" in line.lower()]
    return "<pre style='font-size:16px;white-space:pre-wrap'>" + html.escape("\n".join(hits)) + "</pre>"
