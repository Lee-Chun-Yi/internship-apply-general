"""Archive one submitted application: applications/<date>_<company>_<role>/ with the exact resume PDF and answers.md.

Usage:
  python -I scripts/save_applied.py --date 2027-01-15 --company Example --role "Software Intern" \
      --resume A --answers answers_tmp.md [--resume-pdf path/to/tailored.pdf] [--status APPLIED]

--resume: a resume id from career/profile.yaml (copied at call time, so call it right after submitting),
          or "none" when the portal used a stored resume (say which one in answers.md).
--resume-pdf: the exact PDF uploaded when it was not the stock file for that id; copied instead.
--answers: a UTF-8 markdown file with every field and essay verbatim; "-" reads stdin.
Prints the folder path. Never overwrites an existing answers.md unless --force is given.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I does not add the script folder
import wsconfig  # noqa: E402


def slug(text: str) -> str:
    text = re.sub(r'[<>:"/\\|?*,]', " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"-{2,}", "-", text.replace(" ", "-"))[:70].rstrip("-")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--company", required=True)
    ap.add_argument("--role", required=True)
    ap.add_argument("--resume", required=True, help="resume id from profile.yaml, or none")
    ap.add_argument("--resume-pdf", help="the PDF actually uploaded, if not the stock file for --resume")
    ap.add_argument("--answers", required=True)
    ap.add_argument("--status", default="APPLIED")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    src = None
    if a.resume_pdf:
        src = Path(a.resume_pdf)
    elif a.resume != "none":
        try:
            src = wsconfig.resume_file(a.resume)
        except KeyError as e:
            print(e, file=sys.stderr)
            return 1
    if src is not None and not src.is_file():
        print(f"MISSING resume PDF: {src}", file=sys.stderr)
        return 1

    folder = wsconfig.APPS / f"{a.date}_{slug(a.company)}_{slug(a.role)}"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "answers.md"
    if target.exists() and not a.force:
        print(f"EXISTS (use --force): {target}", file=sys.stderr)
        return 1
    body = sys.stdin.read() if a.answers == "-" else Path(a.answers).read_text(encoding="utf-8")
    if src is None:
        note = "portal-stored resume (see below)"
    else:
        note = f"{a.resume} — {src.name}" + (" (custom file)" if a.resume_pdf else "") + "; copy in this folder"
    header = f"# {a.company} — {a.role}\n\n- Date: {a.date}\n- Status at archive time: {a.status}\n- Resume: {note}\n\n"
    target.write_text(header + body.strip() + "\n", encoding="utf-8")
    if src is not None:
        shutil.copy2(src, folder / src.name)
    print(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
