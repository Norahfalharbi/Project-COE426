# Privacy-Preserving Electricity Billing Using Homomorphic Encryption

## Overview

This project demonstrates how a cloud service can calculate an electricity bill without accessing individual household consumption values.

The household component encrypts hourly electricity readings using Paillier homomorphic encryption. The cloud calculates an encrypted bill using those readings and a public electricity rate. An authorized client decrypts the final result.

The prototype runs locally through the terminal. It does not require a physical smart meter or a cloud account.

## Project Objectives

- Protect individual consumption values during cloud computation.
- Calculate electricity bills using encrypted readings.
- Verify that decrypted totals match ordinary billing.
- Evaluate processing time and encrypted data size.

## Tools and Dependencies

- Python 3
- pandas: dataset preparation
- phe: Paillier encryption and encrypted computation
- gmpy2: accelerated large-integer arithmetic
- matplotlib: evaluation charts

Install the dependencies:

```bash
py -m pip install pandas phe gmpy2 matplotlib
```

On systems where the Python command is `python3`, replace `py` with `python3`.

The prototype uses 2048-bit Paillier keys. We use `gmpy2` to improve the performance of the arithmetic operations used by Paillier encryption.

## Project Files

| File | Purpose |
|---|---|
| `meter.py` | Prepares readings, generates keys, encrypts consumption values, and saves the request |
| `cloud.py` | Calculates the encrypted bill using the request and public rate |
| `client.py` | Decrypts the bill, checks correctness, and prints results |
| `main.py` | Runs the complete meter, cloud, and client workflow |
| `correctness_tests.py` | Tests zero, constant, and variable consumption |
| `evaluation.py` | Measures performance and payload sizes |
| `plot_results.py` | Generates charts from the evaluation summary |
| `evaluation_runs.csv` | Individual evaluation measurements |
| `evaluation_summary.csv` | Median measurements for each dataset size |
| `charts/` | Generated evaluation charts |

## Dataset

The project uses the **Individual Household Electric Power Consumption** dataset from the UCI Machine Learning Repository.

Download it here:

https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption

Extract the downloaded ZIP file and place `household_power_consumption.txt` in the same folder as the Python scripts.

The dataset is downloaded separately and is not included in this repository.

The program uses the `Date`, `Time`, and `Global_active_power` columns. It converts one-minute power measurements into energy in Wh, aggregates them into hourly totals, and rounds each hourly total to an integer Wh value.

Both ordinary and encrypted billing use the same rounded readings. The demonstration selects a complete day, while evaluation selects complete consecutive windows of 24, 168, and 720 hours.

## Billing Calculation

Consumption is represented in integer watt-hours, and the public rate is represented in integer halalas per kWh.

The default illustrative rate is:

```text
20 halalas/kWh = SAR 0.20/kWh
```

This is an experimental rate, not an official tariff.

The calculation is:

```text
Weighted total = sum(hourly consumption in Wh × rate in halalas/kWh)

Bill in SAR = weighted total / 100000
```

For example:

```text
Consumption: 56508 Wh
Rate: 20 halalas/kWh

Weighted total = 56508 × 20 = 1130160
Bill = 1130160 / 100000 = SAR 11.3016
Displayed bill = SAR 11.30
```

Correctness checks compare the exact integer totals before currency rounding.

## System Workflow

1. The meter prepares hourly electricity readings.
2. The meter generates a public/private key pair.
3. The meter encrypts each reading with the public key.
4. The cloud receives encrypted readings, the public key, and the public rate.
5. The cloud calculates the encrypted weighted total.
6. The authorized client decrypts the final total and converts it to SAR.
7. Local verification compares the result with ordinary billing.

The components exchange generated JSON files:

| File | Contents |
|---|---|
| `request.json` | Encrypted readings, public key, rate, and metadata |
| `result.json` | Encrypted billing result |
| `private_key.json` | Private-key information kept locally |

## Running the Demonstration

Run the complete workflow:

```bash
py main.py
```

Alternatively, run the components in order:

```bash
py meter.py
py cloud.py
py client.py
```

Successful output includes the decrypted bill and:

```text
Results match: True
```

The client accesses the original dataset locally for verification. It does not send those plaintext readings to the cloud program.

## Correctness Tests

Run:

```bash
py correctness_tests.py
```

The tests execute the actual cloud program using temporary request and result files.

| Case | Consumption | Expected bill |
|---|---|---:|
| Zero | 24 readings of 0 Wh | SAR 0.00 |
| Constant | 24 readings of 1000 Wh | SAR 4.80 |
| Variable | 1000, 2000, and 1500 Wh | SAR 0.90 |

All three cases passed with exact agreement before rounding.

The tests do not replace the existing demonstration request, result, or private-key files.

## Performance Evaluation

Run:

```bash
py evaluation.py
```

The evaluation uses:

- 24, 168, and 720 consecutive hourly readings
- Five repetitions per dataset size
- 2048-bit Paillier keys
- `gmpy2` acceleration
- Median measurements for each dataset size

Each repetition generates a fresh key pair. Key generation is measured separately.

The program measures:

- Key-generation time
- Ordinary billing calculation time
- Encryption time
- Encrypted billing calculation time
- Decryption time
- Ordinary JSON payload size
- Encrypted JSON payload size
- Serialized public-key size

Encrypted calculation timings measure the equivalent billing computation in memory. They exclude file operations, serialization, process startup, and network transfer.

Payload sizes use compact UTF-8 JSON with corresponding timestamps and public-rate fields. Public-key size is reported separately.

Generated files:

| File | Contents |
|---|---|
| `results.csv` | Most recent individual run |
| `evaluation_runs.csv` | All 15 evaluation runs |
| `evaluation_summary.csv` | Three rows of median results |

Running evaluation again replaces these files. Preserve copies before comparing different software configurations.

Performance depends on the computer and installed software. Record the processor, RAM, operating system, and dependency versions alongside reported results.

## Generating Charts

After evaluation, run:

```bash
py plot_results.py
```

The script creates:

```text
charts/
    encryption_time.png
    calculation_decryption.png
    payload_sizes.png
```

The charts show median results from the saved evaluation summary. Payload sizes use decimal kB, where 1 kB = 1000 bytes.

Regenerate the charts whenever the evaluation results change.

## Privacy Assumptions and Limitations

- The household application, meter preparation, and private-key holder are trusted.
- The cloud is assumed to follow the calculation while attempting to learn private inputs.
- The cloud program receives encrypted readings and public information, not the private key.
- Timestamps, reading counts, and the public rate remain visible.
- The final bill reveals information about aggregate consumption to whoever decrypts it.
- The prototype does not verify whether a meter reports truthful readings.
- It does not prove that a malicious cloud calculated the bill correctly.
- The components run on one laptop, so separate files simulate roles rather than provide operating-system isolation.
- Private keys are stored locally in plaintext for this educational prototype.
- The prototype supports a fixed public rate and excludes taxes and tiered tariffs.
- The results establish correctness for the tested inputs, not production readiness.


## Team Contributions

| Member | Main responsibility |
|---|---|
| Fatima Albukhamsin | Dataset preparation, meter simulation, key generation, and encryption |
| Fatima Labban | Cloud computation and encrypted billing |
| Norah Alharbi | Decryption verification, integration, correctness tests, evaluation, and charts |
