# Collection Tracker

This Python program opens a desktop window where you can register each payment with a button or by pressing `Enter`.
It automatically saves the real date and time, then shows charts for:

- The most efficient hours from 8 AM to 7 PM
- The most efficient weekdays from Monday to Friday

## Files

- `collection_tracker.py`: main program
- `payment_log.csv`: created automatically after the first payment is registered

## How to run

1. Make sure Python 3 is installed.
2. Install the required package:

```bash
python3 -m pip install -r requirements.txt
```

3. Run the program:

```bash
python3 collection_tracker.py
```

## How to use

When the window is open:

- Click `Register Payment` or press `Enter` to save a payment in real time.
- Click `Show Charts` to open the efficiency charts.
- Click `Refresh Summary` to reload the saved data.

Each time you register a payment, the program stores the current local date and time automatically in `payment_log.csv`.
