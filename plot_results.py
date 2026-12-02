from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "charts"
OUTPUT_DIR.mkdir(exist_ok=True)

data = pd.read_csv(BASE_DIR / "evaluation_summary.csv")
data = data.sort_values("number_of_readings")

sizes = data["number_of_readings"]
labels = sizes.astype(str).tolist()
positions = list(range(len(data)))


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / filename, dpi=300)
    plt.close()


# Chart 1: Encryption time.
plt.figure(figsize=(7, 4))
bars = plt.bar(
    labels,
    data["median_encryption_seconds"],
    color="#2563eb",
)

plt.bar_label(bars, fmt="%.2f", padding=4)
plt.title("Encryption Time by Dataset Size")
plt.xlabel("Number of hourly readings")
plt.ylabel("Median time (seconds)")
plt.margins(y=0.15)
save_chart("encryption_time.png")


# Chart 2: Encrypted calculation and decryption.
plt.figure(figsize=(7, 4))
width = 0.35

plt.bar(
    [x - width / 2 for x in positions],
    data["median_encrypted_calculation_seconds"],
    width=width,
    label="Encrypted calculation",
    color="#2563eb",
)

plt.bar(
    [x + width / 2 for x in positions],
    data["median_decryption_seconds"],
    width=width,
    label="Decryption",
    color="#14b8a6",
)

plt.xticks(positions, labels)
plt.title("Calculation and Decryption Time")
plt.xlabel("Number of hourly readings")
plt.ylabel("Median time (seconds)")
plt.legend()
save_chart("calculation_decryption.png")


# Chart 3: Payload sizes; decimal kB, excluding the public key.
plt.figure(figsize=(7, 4))

plt.bar(
    [x - width / 2 for x in positions],
    data["median_ordinary_payload_bytes"] / 1000,
    width=width,
    label="Ordinary",
    color="#14b8a6",
)

plt.bar(
    [x + width / 2 for x in positions],
    data["median_encrypted_payload_bytes"] / 1000,
    width=width,
    label="Encrypted",
    color="#2563eb",
)

plt.xticks(positions, labels)
plt.title("Ordinary and Encrypted Payload Sizes")
plt.xlabel("Number of hourly readings")
plt.ylabel("Median size (kB)")
plt.legend()
save_chart("payload_sizes.png")

print("Three charts saved in:", OUTPUT_DIR)