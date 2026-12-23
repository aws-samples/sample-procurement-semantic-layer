# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""One-time move of docs/*.md (the old portal) to the Workshop Studio layout in content/.

Run once from the repository root: python3 workshop/convert_docs.py
It writes content/<path>/index.en.md files with front matter, moves images to static/images,
turns copy blocks into the code directive and mermaid fences into the mermaid directive,
merges the side-by-side image tables into one image, and rewrites the links between pages.
"""
import pathlib
import re
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
CONTENT = ROOT / "content"
IMAGES = ROOT / "static" / "images"

# old file -> (new folder under content/, weight, title in the menu)
PAGES = {
    "architecture.md": ("architecture", 20, "Architecture"),
    "lab-1-semantic-layer.md": ("quick-start/lab-1-semantic-layer", 10, None),
    "lab-2-upload-file.md": ("quick-start/lab-2-upload-file", 20, None),
    "lab-3-edit-semantic-layer.md": ("quick-start/lab-3-edit-semantic-layer", 30, None),
    "lab-5-data-quality.md": ("long-term/lab-5-data-quality", 10, None),
    "lab-6-governed-metrics.md": ("long-term/lab-6-governed-metrics", 20, None),
    "lab-7-steward-review.md": ("long-term/lab-7-steward-review", 30, None),
    "lab-8-roles-and-column-access.md": ("long-term/lab-8-roles-and-column-access", 40, None),
    "lab-9-contracts-and-data.md": ("long-term/lab-9-contracts-and-data", 50, None),
    "lab-10-data-and-documents-context.md": ("long-term/lab-10-data-and-documents-context", 60, None),
    "prerequisites-temporary-account.md": ("getting-started/aws-event", 10, "At an AWS event"),
    "prerequisites-own-account.md": ("getting-started/self-service", 20, "In your own AWS account"),
}
LINKS = {name: "/" + folder for name, (folder, _, _) in PAGES.items()}
LINKS.update({"index.md": "/", "prerequisites.md": "/getting-started"})


def front_matter(title, weight):
    t = title.replace('"', '\\"')
    return f'---\ntitle: "{t}"\nweight: {weight}\n---\n\n'


def merge_images(paths, labels, out):
    """Put tall screenshots side by side in one image, with a short label above each."""
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = max(i.height for i in ims)
    ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    gap, head = 24, 56 if any(labels) else 0
    w = sum(i.width for i in ims) + gap * (len(ims) - 1)
    canvas = Image.new("RGB", (w, h + head), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=30)
    for name in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/urw-base35/NimbusSans-Bold.otf"):
        try:
            font = ImageFont.truetype(name, 30)
            break
        except OSError:
            pass
    x = 0
    for im, label in zip(ims, labels):
        if label:
            draw.text((x + 8, 12), label, fill="black", font=font)
        canvas.paste(im, (x, head))
        x += im.width + gap
    canvas.save(out, optimize=True)


def side_by_side(md, stem):
    """Replace a table whose body row holds only images with one merged image."""
    lines = md.split("\n")
    out, i, n = [], 0, 0
    while i < len(lines):
        if (i + 2 < len(lines) and lines[i].startswith("|") and re.match(r"^\|[-| ]+\|$", lines[i + 1])
                and lines[i + 2].startswith("| ![")):
            head = [c.strip().strip("*") for c in lines[i].strip("|").split("|")]
            cells = re.findall(r"!\[([^\]]*)\]\(img/([^)]+)\)", lines[i + 2])
            n += 1
            name = f"{stem}-compare-{n}.png"
            merge_images([DOCS / "img" / f for _, f in cells], head if any(head) else [""] * len(cells),
                         IMAGES / name)
            alt = " | ".join(a for a, _ in cells)
            out.append(f"![{alt}](/static/images/{name})")
            i += 3
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def convert_blocks(md):
    """Copy blocks (``` with no language) -> code directive with a copy button. Mermaid -> directive."""
    out, inside, kind = [], False, None
    for line in md.split("\n"):
        m = re.match(r"^```(\w*)\s*$", line)
        if m and not inside:
            inside, kind = True, m.group(1)
            if kind == "mermaid":
                out.append(":::code{language=mermaid}")
            elif kind:
                out.append(f":::code{{language={kind} showCopyAction=true showLineNumbers=false}}")
            else:
                out.append(":::code{showCopyAction=true showLineNumbers=false}")
            continue
        if m and inside and not m.group(1):
            inside = False
            out.append(":::")
            continue
        out.append(line)
    return "\n".join(out)


def rewrite_links(md):
    def repl(m):
        text, target, anchor = m.group(1), m.group(2), m.group(3) or ""
        if target.startswith(("http://", "https://", "mailto:")):
            return m.group(0)
        if target.startswith("img/"):
            return f"[{text}](/static/images/{target[4:]}{anchor})"
        if target in LINKS:
            return f"[{text}]({LINKS[target]}{anchor})"
        if target.startswith("../labs/lab-2-upload-file/"):
            f = target.rsplit("/", 1)[1]
            return f":link[{text}]{{href=\":assetUrl{{path='/{f}' source=s3}}\"}}"
        return m.group(0)
    return re.sub(r"\[([^\]]*)\]\(([^)#\s]+)(#[^)\s]*)?\)", repl, md)



def convert(name, folder, weight, title):
    md = (DOCS / name).read_text()
    first = md.split("\n", 1)[0]
    page_title = first.lstrip("# ").strip()
    body = md.split("\n", 1)[1].lstrip("\n")
    body = side_by_side(body, pathlib.Path(name).stem)
    body = rewrite_links(body)
    body = convert_blocks(body)
    dest = CONTENT / folder / "index.en.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(front_matter(title or page_title, weight) + body)
    return dest


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    for f in (DOCS / "img").glob("*"):
        shutil.copy2(f, IMAGES / f.name)
    for name, (folder, weight, title) in PAGES.items():
        print("wrote", convert(name, folder, weight, title).relative_to(ROOT))


if __name__ == "__main__":
    main()
