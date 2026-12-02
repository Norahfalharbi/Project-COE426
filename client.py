from phe import paillier
import json
from pathlib import Path
from time import perf_counter
from meter import (
    load_dataset,
    prepare_meter_data,
    select_complete_day,
    convert_to_hourly_readings,
    extract_readings,
)


BASE_DIR = Path(__file__).resolve().parent
PRIVATE_KEY_FILE = BASE_DIR / "private_key.json"
RESULT_FILE = BASE_DIR / "result.json"
REQUEST_FILE = BASE_DIR / "request.json"

# Read private key 
with PRIVATE_KEY_FILE.open("r", encoding="utf-8") as file:
    key_data = json.load(file)

public_key = paillier.PaillierPublicKey(
    int(key_data["n"])
)

private_key = paillier.PaillierPrivateKey(
    public_key,
    int(key_data["p"]),
    int(key_data["q"])
)

# Read the encrypted from the cloud
with RESULT_FILE.open("r", encoding="utf-8") as file:
    result_data = json.load(file)

encrypted_total = paillier.EncryptedNumber(
    public_key,
    int(result_data["encrypted_total"]),
    result_data["exponent"]
)

# Decrypt the final encrypted total
start = perf_counter()
decrypted_total = private_key.decrypt(encrypted_total)
decryption_time = perf_counter() - start

# Convert to Riyal
final_bill = decrypted_total / 100000

with REQUEST_FILE.open("r", encoding="utf-8") as file:
    request_data = json.load(file)

print("Selected date:", request_data.get("selected_date", "N/A"))
print("Number of hourly readings:", result_data.get("number_of_readings", "N/A"))
print("Decrypted total:", decrypted_total)
print("Final bill:", round(final_bill, 2), "SAR")
print("Decryption time:", round(decryption_time, 4), "seconds")


# Prepare the same readings locally without generating new keys.
data = load_dataset(BASE_DIR / "household_power_consumption.txt")
meter_data = prepare_meter_data(data)

_, one_day = select_complete_day(
    meter_data,
    request_data["selected_date"]
)

hourly_data = convert_to_hourly_readings(one_day)
readings = extract_readings(hourly_data)

# Calculate the ordinary bill using the same readings and rate.
rate = request_data["rate_halala_per_kwh"]

start = perf_counter()
ordinary_total = sum(readings) * rate
ordinary_time = perf_counter() - start

# Compare exact integer totals before rounding.
results_match = decrypted_total == ordinary_total

print(f"Ordinary bill: {ordinary_total / 100000:.2f} SAR")
print(f"Results match: {results_match}")
print(f"Ordinary calculation time: {ordinary_time:.9f} seconds")