from pathlib import Path
import subprocess
import sys


BASE_DIR = Path(__file__).resolve().parent


def main():
    stages = [
        ("Preparing and encrypting readings", "meter.py"),
        ("Calculating the encrypted bill", "cloud.py"),
        ("Decrypting and checking the bill", "client.py"),
    ]

    for description, filename in stages:
        print(f"\n--- {description} ---", flush=True)

        subprocess.run(
            [sys.executable, str(BASE_DIR / filename)],
            cwd=BASE_DIR,
            check=True,
        )

    print("\nAll three stages completed successfully.")


if __name__ == "__main__":
    main()