from pathlib import Path

from meter import (
    load_dataset,
    prepare_meter_data,
    select_complete_day,
    convert_to_hourly_readings,
    extract_readings,
)
from time import perf_counter
from meter import generate_keys, encrypt_readings
import csv
import json
from statistics import median

BASE_DIR = Path(__file__).resolve().parent


def main(number_of_readings=24):
    data = load_dataset(
        BASE_DIR / "household_power_consumption.txt"
    )
    meter_data = prepare_meter_data(data)

    # Reject duplicate timestamps before counting complete hours.
    if meter_data["Datetime"].duplicated().any():
        raise ValueError("The dataset contains duplicate timestamps.")

    # Aggregate the dataset into hourly energy readings.
    hourly_data = (
        meter_data.resample("h", on="Datetime")
        .agg(
            Energy_Wh=("Energy_Wh", "sum"),
            Number_of_readings=("Energy_Wh", "count"),
        )
        .reset_index()
    )

    # Find a consecutive window with 60 readings in every hour.
    complete_hours = hourly_data["Number_of_readings"].eq(60)

    valid_windows = (
        complete_hours
        .rolling(number_of_readings)
        .sum()
        .eq(number_of_readings)
    )

    matching_ends = hourly_data.index[valid_windows]

    if matching_ends.empty:
        raise ValueError(
            f"No complete consecutive window of "
            f"{number_of_readings} hours was found."
        )

    end = int(matching_ends[0])
    start = end - number_of_readings + 1
    hourly_data = hourly_data.iloc[start:end + 1].copy()

    hourly_data["Energy_Wh_Integer"] = (
        hourly_data["Energy_Wh"].round().astype(int)
    )

    readings = extract_readings(hourly_data)
    selected_date = hourly_data["Datetime"].iloc[0].date()

    print("Evaluation start:", hourly_data["Datetime"].iloc[0])
    print("Evaluation end:", hourly_data["Datetime"].iloc[-1])
    print("Number of hourly readings:", len(readings))
    print("Total consumption:", sum(readings), "Wh")

    rate = 20  # Illustrative rate: halalas per kWh.

    # Measure key generation separately.
    start = perf_counter()
    public_key, private_key = generate_keys(key_length=2048)
    key_time = perf_counter() - start

    # Measure ordinary billing.
    start = perf_counter()
    ordinary_total = sum(readings) * rate
    ordinary_time = perf_counter() - start

    # Measure encryption.
    start = perf_counter()
    encrypted_readings = encrypt_readings(readings, public_key)
    encryption_time = perf_counter() - start

    # Benchmark the same encrypted calculation used by cloud.py.
    # This measures computation only, excluding JSON and file operations.
    start = perf_counter()
    encrypted_total = encrypted_readings[0] * rate

    for reading in encrypted_readings[1:]:
        encrypted_total += reading * rate

    cloud_time = perf_counter() - start

    # Measure decryption.
    start = perf_counter()
    decrypted_total = private_key.decrypt(encrypted_total)
    decryption_time = perf_counter() - start

    # Check exact totals before converting to SAR.
    correct = decrypted_total == ordinary_total

    print(f"\nOrdinary bill: {ordinary_total / 100000:.2f} SAR")
    print(f"Decrypted bill: {decrypted_total / 100000:.2f} SAR")
    print("Results match:", correct)

    print(f"\nKey generation: {key_time:.6f} seconds")
    print(f"Ordinary calculation: {ordinary_time:.9f} seconds")
    print(f"Encryption: {encryption_time:.6f} seconds")
    print(f"Encrypted calculation: {cloud_time:.6f} seconds")
    print(f"Decryption: {decryption_time:.6f} seconds")

    if not correct:
        raise ValueError("The encrypted and ordinary totals do not match.")
    # Use the same timestamps and public rate in both payloads.
    timestamps = hourly_data["Datetime"].dt.strftime(
        "%Y-%m-%d %H:%M"
    ).tolist()

    ordinary_payload = {
        "unit": "Wh",
        "rate_halala_per_kwh": rate,
        "readings": [
            {"timestamp": timestamp, "value": reading}
            for timestamp, reading in zip(timestamps, readings)
        ],
    }

    encrypted_payload = {
        "unit": "Wh",
        "rate_halala_per_kwh": rate,
        "readings": [
            {
                "timestamp": timestamp,
                "ciphertext": str(reading.ciphertext()),
                "exponent": reading.exponent,
            }
            for timestamp, reading in zip(
                timestamps, encrypted_readings
            )
        ],
    }

    # Measure serialized UTF-8 bytes with identical JSON formatting.
    def json_size(value):
        return len(
            json.dumps(
                value, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        )

    ordinary_bytes = json_size(ordinary_payload)
    encrypted_bytes = json_size(encrypted_payload)
    public_key_bytes = json_size({"n": str(public_key.n)})

    print(f"\nOrdinary payload: {ordinary_bytes} bytes")
    print(f"Encrypted payload: {encrypted_bytes} bytes")
    print(f"Public key separately: {public_key_bytes} bytes")

    # Save this run's measurements.
    result = {
        "selected_date": str(selected_date),
        "number_of_readings": len(readings),
        "key_bits": public_key.n.bit_length(),
        "results_match": correct,
        "key_generation_seconds": key_time,
        "ordinary_calculation_seconds": ordinary_time,
        "encryption_seconds": encryption_time,
        "encrypted_calculation_seconds": cloud_time,
        "decryption_seconds": decryption_time,
        "ordinary_payload_bytes": ordinary_bytes,
        "encrypted_payload_bytes": encrypted_bytes,
        "public_key_bytes": public_key_bytes,
    }

    output_path = BASE_DIR / "results.csv"

    with output_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=list(result))
        writer.writeheader()
        writer.writerow(result)

    print("Results saved to:", output_path.name)
    return result

if __name__ == "__main__":
    all_runs = []
    summaries = []

    runs_path = BASE_DIR / "evaluation_runs.csv"
    summary_path = BASE_DIR / "evaluation_summary.csv"

    for size in [24, 168, 720]:
        size_runs = []

        for run_number in range(1, 6):
            print(
                f"\n===== {size} readings: "
                f"run {run_number}/5 =====",
                flush=True,
            )

            result = main(size)
            result["run"] = run_number

            size_runs.append(result)
            all_runs.append(result)

            # Save completed runs immediately.
            with runs_path.open(
                "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.DictWriter(
                    file, fieldnames=list(all_runs[0])
                )
                writer.writeheader()
                writer.writerows(all_runs)

        measured_fields = [
            field for field in size_runs[0]
            if field.endswith("_seconds")
            or field.endswith("_bytes")
        ]

        summary = {
            "selected_date": size_runs[0]["selected_date"],
            "number_of_readings": size,
            "key_bits": size_runs[0]["key_bits"],
            "repetitions": len(size_runs),
            "all_results_match": all(
                row["results_match"] for row in size_runs
            ),
        }

        for field in measured_fields:
            summary[f"median_{field}"] = median(
                row[field] for row in size_runs
            )

        summaries.append(summary)

        # Save one summary row per completed dataset size.
        with summary_path.open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file, fieldnames=list(summaries[0])
            )
            writer.writeheader()
            writer.writerows(summaries)

        print(f"\nMedian results for {size} readings:")

        for field in measured_fields:
            value = summary[f"median_{field}"]
            print(f"{field}: {value:.9f}")

    print("\nAll experiments completed.")
    print("Saved:", runs_path.name)
    print("Saved:", summary_path.name)