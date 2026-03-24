#!/usr/bin/env python3
"""
fill_template.py — Fill report_template.html with JSON data, export PDF
Usage: python fill_template.py data.json output.pdf [--html]
"""
import sys, json, re
from pathlib import Path

TEMPLATE_PATH = Path(__file__).parent.parent / "assets" / "report_template.html"

def fill(template: str, data: dict) -> str:
    """Replace all {{key}} placeholders with values from data (flat + nested)."""
    flat = {}
    def _flatten(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                _flatten(v, f"{prefix}{k}_" if prefix else f"{k}_")
        elif isinstance(obj, list):
            for i, v in enumerate(obj, 1):
                _flatten(v, f"{prefix}{i}_")
        else:
            key = prefix.rstrip("_")
            flat[key] = str(obj) if obj is not None else ""
    _flatten(data)

    # Also expose top-level keys directly
    for k, v in data.items():
        if isinstance(v, str):
            flat[k] = v

    def replacer(m):
        key = m.group(1).strip()
        return flat.get(key, f"[{key}]")

    return re.sub(r'\{\{([^}]+)\}\}', replacer, template)


def generate(json_path: str, out_pdf: str, save_html: bool = False):
    data     = json.loads(Path(json_path).read_text(encoding="utf-8"))
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    html     = fill(template, data)

    html_path = Path(out_pdf).with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")
    if save_html:
        print(f"HTML saved: {html_path}")

    from weasyprint import HTML
    HTML(string=html, base_url=str(TEMPLATE_PATH.parent)).write_pdf(out_pdf)
    print(f"PDF generated: {out_pdf}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python fill_template.py data.json output.pdf [--html]")
        sys.exit(1)
    save_html = "--html" in sys.argv
    generate(sys.argv[1], sys.argv[2], save_html)
