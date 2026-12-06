from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.sourcing.synthetic import generate_cohort, write_csv

if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "data" / "synthetic_cohort.csv"
    rows = generate_cohort()
    write_csv(rows, destination)
    print(f"Generated {len(rows)} synthetic borrower profiles: {destination}")
