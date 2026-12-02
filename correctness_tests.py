import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from phe import paillier


BASE_DIR = Path(__file__).resolve().parent


def main():
    public_key, private_key = paillier.generate_paillier_keypair(
        n_length=2048
    )

    rate = 20  # Illustrative rate: halalas per kWh.

    cases = {
        "Zero consumption": [0] * 24,
        "Constant consumption": [1000] * 24,
        "Variable consumption": [1000, 2000, 1500],
    }

    for name, readings in cases.items():
        encrypted_readings = [
            public_key.encrypt(value) for value in readings
        ]

        request = {
            "selected_date": "synthetic-test",
            "unit": "Wh",
            "rate_halala_per_kwh": rate,
            "public_key": {"n": str(public_key.n)},
            "readings": [
                {
                    "ciphertext": str(value.ciphertext()),
                    "exponent": value.exponent,
                }
                for value in encrypted_readings
            ],
        }

        # Use a temporary folder to protect your existing demo files.
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)

            shutil.copy2(
                BASE_DIR / "cloud.py",
                test_dir / "cloud.py",
            )

            (test_dir / "request.json").write_text(
                json.dumps(request),
                encoding="utf-8",
            )

            # Run the actual cloud program.
            # No private-key file is provided.
            subprocess.run(
                [sys.executable, str(test_dir / "cloud.py")],
                cwd=test_dir,
                check=True,
                capture_output=True,
                text=True,
            )

            result = json.loads(
                (test_dir / "result.json").read_text(
                    encoding="utf-8"
                )
            )

        encrypted_total = paillier.EncryptedNumber(
            public_key,
            int(result["encrypted_total"]),
            result["exponent"],
        )

        actual = private_key.decrypt(encrypted_total)
        expected = sum(readings) * rate

        if actual != expected:
            raise AssertionError(
                f"{name}: expected {expected}, got {actual}"
            )

        print(
            f"PASS: {name} | "
            f"Expected: {expected / 100000:.2f} SAR | "
            f"Actual: {actual / 100000:.2f} SAR"
        )

    print("\nAll 3 correctness tests passed.")


if __name__ == "__main__":
    main()