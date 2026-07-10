import subprocess
import sys

with open("pytest_output_captured.txt", "w") as f:
    process = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_watsons_parser.py", "-v"],
        stdout=f, stderr=subprocess.STDOUT
    )

print(f"Pytest exited with {process.returncode}")
