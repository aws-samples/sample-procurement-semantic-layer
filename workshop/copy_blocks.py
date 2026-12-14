# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Give every text the participant copies a copy icon, as close to the text as Workshop Studio allows.

- A one-line block (a question, a name, a value) becomes the inline code directive
  :code[text]{showCopyAction=true}: the icon sits right after the text.
- A block of several lines (commands, JSON) becomes the code block directive with showCopyAction=true.
Works for blocks at the start of a line and for blocks indented inside a list item.
Run from the repository root: python3 workshop/copy_blocks.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^(\s*)```(\w*)\s*$")
OPEN = re.compile(r"^(\s*):::code\{([^}]*)\}\s*$")


def inline(indent, text):
    t = text.replace("\\", "\\\\").replace("]", "\\]")
    return f"{indent}:code[{t}]{{showCopyAction=true}}"


def convert(md):
    lines, out, i = md.split("\n"), [], 0
    while i < len(lines):
        f, o = FENCE.match(lines[i]), OPEN.match(lines[i])
        if f or (o and "mermaid" not in o.group(2)):
            indent = (f or o).group(1)
            lang = f.group(2) if f else (re.search(r"language=(\w+)", o.group(2)) or [None, ""])[1]
            if lang == "mermaid":
                out.append(lines[i]); i += 1; continue
            end = i + 1
            close = re.compile(r"^\s*```\s*$") if f else re.compile(r"^\s*:::\s*$")
            while end < len(lines) and not close.match(lines[end]):
                end += 1
            body = [l[len(indent):] if l.startswith(indent) else l.lstrip() for l in lines[i + 1:end]]
            if len(body) == 1 and body[0].strip():
                out.append(inline(indent, body[0].strip()))
            else:
                props = (f"language={lang} " if lang else "") + "showCopyAction=true showLineNumbers=false"
                out.append(f"{indent}:::code{{{props}}}")
                out.extend(indent + b if b else b for b in body)
                out.append(f"{indent}:::")
            i = end + 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def main():
    for page in sorted(ROOT.glob("content/**/*.en.md")):
        before = page.read_text()
        after = convert(before)
        if after != before:
            page.write_text(after)
            print("copy icons:", page.relative_to(ROOT))


if __name__ == "__main__":
    main()
