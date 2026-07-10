import polars as pl
import os

print("--- PIPELINE VALIDATION REPORT ---")
output_dir = "output"
master_path = os.path.join(output_dir, "master_market_comparison.csv")

if not os.path.exists(master_path):
    print("ERROR: Master file not found")
    exit(1)

df = pl.read_csv(master_path)

print(f"Total Baris Keseluruhan: {df.height}")

print("\n--- Jumlah Baris Per Platform ---")
for row in df.group_by("platform").len().sort("platform").iter_rows(named=True):
    print(f"{row['platform']}: {row['len']}")

print("\n--- Distribusi Match Status ---")
for row in df.group_by("match_status").len().sort("len", descending=True).iter_rows(named=True):
    print(f"{row['match_status']}: {row['len']}")

null_id_count = df.filter(pl.col("record_id").is_null()).height
duplicate_id_count = df.height - df["record_id"].n_unique()

print("\n--- Record ID Checks ---")
print(f"Jumlah null record_id: {null_id_count}")
print(f"Jumlah duplikat record_id: {duplicate_id_count}")

invalid_eligible = df.filter(pl.col("market_comparison_eligible") & (pl.col("retailer_count") < 2)).height
print(f"Jumlah eligible dengan retailer_count < 2: {invalid_eligible}")

print(f"\nLokasi file output: {os.path.abspath(output_dir)}")
