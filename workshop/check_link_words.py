"""Fail when a page uses a separate reference link like ([guide](url)) instead of a link on the words it documents."""
import pathlib, re, sys
bad = []
for p in pathlib.Path("content").rglob("*.md"):
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if re.search(r"\(\[(guide|reference|docs|source|here|link)\]\(", line, re.I):
            bad.append(f"{p}:{i}")
if bad:
    print("separate reference links (put the link on the words instead):\n" + "\n".join(bad))
    sys.exit(1)
print("link words OK")
