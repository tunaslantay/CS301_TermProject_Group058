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

# Include the full build tools and the final evaluation, excluding older runs.
source = materials / "Source_Codes"
for name in ("publish.py", "figures.py", "requirements.txt", "RUN.md",
             "fonts/LiberationSans-Regular.ttf", "fonts/LiberationSans-Bold.ttf",
             "fonts/LICENSE"):
    path = source / name
    if not path.is_file() or path.is_symlink() or not path.stat().st_size:
        missing.append(name)
for folder in ("Source_Codes", "Experiment_Results/evaluation"):
    directory = materials / folder
    entries = [
        path for path in sorted(directory.rglob("*"))
        if not any(part.startswith(".") or part in {"__pycache__", "venv"}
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
