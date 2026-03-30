"""
pdf_generator.py — Step 6: JSON → PDF
调用 skills/assets/report-kit/scripts/export_pdf.py（Playwright Chromium）。
不再维护独立的 reportlab 实现。
"""

import subprocess
import sys
from pathlib import Path

# report-kit 脚本的绝对路径（相对本文件向上两级）
_SCRIPT = Path(__file__).parent.parent / "skills" / "assets" / "report-kit" / "scripts" / "export_pdf.py"

# Playwright page.pdf(scale=...) 的 CSS→PDF 视口缩放比例。
# 有效范围：0.1–2.0（Playwright 限制）。
# 0.82 是在 A4 + margin=14mm 下经验证排版最优的值，不建议改动。
PDF_RENDER_SCALE: float = 0.82


def generate(
    json_path: str | Path,
    out_pdf: str | Path = None,
    pdf_render_scale: float = PDF_RENDER_SCALE,
) -> str | None:
    """
    将 report.json 渲染为 PDF。
    依赖：skills/assets/report-kit/scripts/export_pdf.py + ~/.playwright-libs/

    Args:
        json_path: report.json 路径
        out_pdf: 输出 PDF 路径，默认与 json_path 同目录同名
        pdf_render_scale: Playwright CSS→PDF 缩放比例（0.1–2.0），默认 PDF_RENDER_SCALE

    Returns:
        PDF 路径字符串，失败返回 None
    """
    if not (0.1 <= pdf_render_scale <= 2.0):
        raise ValueError(f"pdf_render_scale 必须在 0.1–2.0 之间，当前值: {pdf_render_scale}")

    json_path = Path(json_path)
    if out_pdf is None:
        out_pdf = json_path.with_suffix(".pdf")
    out_pdf = Path(out_pdf)

    if not _SCRIPT.exists():
        print(f"  ❌ export_pdf.py 未找到: {_SCRIPT}")
        return None

    print(f"\n[Step 6] Rendering PDF: {out_pdf.name}")

    cmd = [
        sys.executable,
        str(_SCRIPT),
        str(json_path),
        str(out_pdf),
        "--scale", str(pdf_render_scale),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(result.stdout.strip())
        return str(out_pdf)
    else:
        print(f"  ❌ PDF 生成失败:\n{result.stderr[-500:]}")
        return None
