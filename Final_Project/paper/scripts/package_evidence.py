"""Build the course research-evidence archive from tracked study materials and the current supplement."""

from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT = Path(__file__).resolve().parents[2]
EVIDENCE = [
    "BRIEF.md", "PACING.md", "report/M2_report.tex",
    "CSE216_Research_Writing_Codebook_v1.0.md",
    "data/REPORT.md", "data/counts.json", "data/decisions.tsv", "data/scripts",
    "codebook", "coding", "sessions", "inference",
    "wildchat/DEFINITION.md", "wildchat/REPORT.md", "wildchat/decisions.tsv",
    "wildchat/coder_brief.md", "wildchat/adjudicator_brief.md",
    "wildchat/results", "wildchat/scripts",
    "analysis", "lit", "report/narratives.md", "paper/CITATIONS.tsv",
    "paper/figures", "paper/scripts/make_figures.py",
]

KIT = [
    "SKILL.md", "kit.py",
    "prompts/coder.md", "prompts/adjudicator.md", "prompts/behavior_codebook.md",
    "study/trace.py", "study/extract_windows.py", "study/inference_codebook.md",
    "study/common.py", "study/apply_rules.py", "study/codes.py", "study/saved_labels.csv",
    "example/coder_a.json", "example/coder_b.json", "example/rulings.json",
    "example/make_workbook.py", "example/smoke_test.py",
]


def main():
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", *EVIDENCE], cwd=PROJECT
    ).decode().split("\0")
    paths = {name for name in tracked if name}
    paths.discard("wildchat/scripts/commit_paths.sh")
    paths.add("paper/supplement_details.pdf")
    paths.add("report/M2_report.pdf")
    paths.update("nirvana_coding_kit/" + name for name in KIT)
    paths.update(["author_review/README.md", "author_review/review.py", "author_review/template.html",
                  "author_review/reviewed_windows.csv"])
    index = (PROJECT / "Supplementary_Evidence.md").read_text()
    for name in re.findall(r"\[[^\]]+\]\(([^)]+)\)", index):
        if name not in paths:
            raise ValueError(f"Evidence index points outside the archive: {name}")

    output = PROJECT / "paper/Supplementary_Evidence_Draft.zip"
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        archive_path = Path(staging) / output.name
        with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr("README.md", index)
            for name in sorted(paths):
                archive.write(PROJECT / name, arcname=name)
        with ZipFile(archive_path) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"Invalid zip member: {bad}")
        archive_path.replace(output)
        kit_zip = Path(staging) / "NIRVANA_Coding_Kit.zip"
        with ZipFile(kit_zip, "w", compression=ZIP_DEFLATED) as archive:
            for name in KIT:
                archive.write(PROJECT / "nirvana_coding_kit" / name, arcname=name)
        with ZipFile(kit_zip) as archive:
            if archive.testzip():
                raise ValueError("NIRVANA coding kit failed the ZIP integrity check")
        kit_zip.replace(output.parent / kit_zip.name)
    print(f"{output.name}: README and {len(paths)} evidence files")


if __name__ == "__main__":
    main()
