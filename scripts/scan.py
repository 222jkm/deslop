#!/usr/bin/env python3
"""Read-only candidate scan for UTF-8 Markdown/plain text. No quality score."""

import argparse
import json
import re
from bisect import bisect_right
from pathlib import Path

RULES = [
    ("L04", r"\bnot\s+(?:just|merely|only)\b", "Check rhetorical amplification."),
    ("L04", r"\b(?:isn['’]t|is\s+not|aren['’]t|are\s+not)\b[^.!?\n]{0,140}[.!?]\s*(?:it|they|this|we)(?:\s+(?:is|are)|['’]s)\b", "Check split negative/positive contrast."),
    ("L04", r"\bnot\b[^.!?\n]{1,140}\bbut\b", "Check whether both halves carry facts."),
    ("L05", r"\b(?:do(?:es)?\s+not|doesn['’]t|don['’]t)\s+(?:(?:necessarily|automatically)\s+)?(?:imply|mean|establish|guarantee)\b|\bthat\s+is\s+not\s+to\s+say\b|\bshould\s+not\s+be\s+(?:confused|taken)\b", "Cut unasked qualification; preserve real inference limits."),
    ("L06", r"\bno\s+(?:fluff|fuss|guessing|compromise|hassle)\b|\bwithout\s+the\s+hassle\b", "Check negative sales tail."),
    ("L08", r"\b(?:here['’]s\s+the\s+thing|at\s+its\s+core|let['’]s\s+be\s+clear|it['’]s\s+worth\s+noting)\b", "Check staged opening."),
    ("L09", r"\b(?:and\s+that\s+changes\s+everything|that['’]s\s+the\s+difference|in\s+conclusion|in\s+short|bottom\s+line)\b", "Check repeated or dramatic conclusion."),
    ("L11", r"\b(?:architecture\s+invites|results?\s+speak|data\s+wants?|design\s+celebrates?|interface\s+understands?|letter\s+sits)\b", "Check figurative agency/location; preserve literal functions."),
    ("L17", r"\b(?:supercharge|unleash|seamless|effortless|cutting-edge|best-in-class|world-class|next-generation)\b", "Check unsupported marketing claim."),
    ("L19", r"\b(?:experts\s+agree|studies\s+show|widely\s+recognized|industry-leading)\b", "Check attribution/evidence."),
    ("L31", r"\b(?:as\s+an\s+ai|great\s+question|let\s+me\s+know\s+if)\b", "Check chat residue."),
]


def prose_mask(text):
    """Blank fenced and inline code; preserve offsets and newlines."""
    output = []
    fence = None
    opening_line = None
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence:
            output.append(re.sub(r"[^\r\n]", " ", line))
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            continue
        if marker and not (marker[1][0] == '`' and '`' in marker[2]):
            fence, opening_line = marker[1], number
            output.append(re.sub(r"[^\r\n]", " ", line))
        else:
            output.append(line)
    masked = "".join(output)
    # Matching delimiters only; unmatched backticks remain visible for review.
    inline = r"(?<!`)(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)"
    # A blank line ends the paragraph; code spans cannot cross it.
    masked = "".join(
        re.sub(inline, lambda m: re.sub(r"[^\r\n]", " ", m[0]), paragraph)
        for paragraph in re.split(r"(\r?\n[ \t]*\r?\n)", masked)
    )
    warnings = [f"Unclosed code fence at line {opening_line}; later text excluded."] if fence else []
    return masked, warnings


def scan(path):
    if path.suffix.lower() not in {".md", ".markdown", ".txt", ".text"}:
        raise ValueError("Expected Markdown/plain-text export (.md, .markdown, .txt, .text).")
    original = path.read_text(encoding="utf-8-sig")
    if '\x00' in original:
        raise ValueError("Input contains NUL bytes; export binary content as text first.")
    masked, warnings = prose_mask(original)
    starts = [0] + [m.end() for m in re.finditer(r"\n", original)]
    findings = []
    for rule, pattern, note in RULES:
        for match in re.finditer(pattern, masked, re.I):
            line = bisect_right(starts, match.start())
            findings.append({"rule": rule, "line": line,
                             "column": match.start() - starts[line - 1] + 1,
                             "match": original[match.start():match.end()],
                             "context": original[max(0, match.start()-60):match.end()+100].strip(),
                             "note": note})
    findings.sort(key=lambda f: (f['line'], f['column'], f['rule']))
    return {"file": str(path), "status": "scanned", "findings": findings, "warnings": warnings,
            "coverage": "Selected lexical patterns only; human review required. No quality verdict."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true", help="Emit one JSON report, including input errors.")
    args = parser.parse_args()
    results = []
    failed = False
    for path in args.files:
        try:
            results.append(scan(path))
        except (OSError, UnicodeError, ValueError) as exc:
            failed = True
            results.append({"file": str(path), "status": "error", "error": str(exc)})
    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    else:
        for result in results:
            if result['status'] == 'error':
                print(f"{result['file']}: ERROR: {result['error']}")
                continue
            for finding in result['findings']:
                print(f"{result['file']}:{finding['line']}:{finding['column']} {finding['rule']} {finding['match']!r}: {finding['note']}")
            for warning in result['warnings']:
                print(f"{result['file']}: WARNING: {warning}")
            print(f"{result['file']}: {len(result['findings'])} candidates. {result['coverage']}")
    return 2 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
