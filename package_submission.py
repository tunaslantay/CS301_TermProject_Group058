"""Build the Group 58 SUCourse archive from the repository root."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
materials = root / "CS301_Project_Supplementary_Materials_Group058"
files = []
missing = []
for kind in ("Report", "Presentation"):
    pdf = root / f"CS301_Project_{kind}_Group058.pdf"
    if pdf.is_file() and pdf.stat().st_size:
        files.append(pdf)
    else:
        missing.append(pdf.name)

# Older runs and the scripts that only draw the PDF files are not submitted.
skip = {"publish.py", "figures.py", "fonts"}
for folder in ("Source_Codes", "Experiment_Results/evaluation"):
    directory = materials / folder
    entries = [
        path for path in sorted(directory.rglob("*"))
        if not any(part.startswith(".") or part in {"__pycache__", "venv"} | skip
                   for part in path.relative_to(directory).parts)
        and path.is_file() and not path.is_symlink()
        and path.suffix not in {".pyc", ".pyo"} and path.stat().st_size
    ]
    if not entries:
        missing.append(folder + " contents")
    files.extend(entries)

if missing:
    raise SystemExit("Missing or empty: " + ", ".join(missing))

output = root / "CS301_Project_Submission_Group058.zip"
with ZipFile(output, "w", ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, path.relative_to(root))
print(output.name)
