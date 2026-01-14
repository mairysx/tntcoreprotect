# Load Testing Script for FastRouter

This script automates the registration of multiple accounts to load test the signup and billing flow. It rotates User-Agent strings for each session and attempts to add a test credit card.

## Prerequisites

1.  **Python 3.8+**
2.  **Pip**

## Installation

1.  Install the required Python packages:

    ```bash
    pip install -r requirements.txt
    ```

2.  Install the Playwright browsers:

    ```bash
    playwright install chromium
    ```

## Usage

Run the script directly:

```bash
python load_test.py
```

By default, it will attempt to register 5 accounts with a concurrency of 2 against `https://dashboard.fastrouter.ai?ref=GPB22877MH`.

### Customization

You can adjust the following variables in `load_test.py`:

*   `NUM_ACCOUNTS`: Total number of accounts to create.
*   `CONCURRENCY`: Number of parallel browser instances.
*   `TARGET_URL`: The URL to test against (can also be passed as a command line argument).

### Selectors

**Note:** Since the live site blocks VPN/Proxy connections, the selectors in the script (`register_account` function) are based on common patterns (Clerk authentication, Stripe elements). If the script fails to find elements on your machine:

1.  Open the website in your browser.
2.  Right-click the input field and select "Inspect".
3.  Update the `page.locator(...)` or `page.get_by_label(...)` calls in `load_test.py` to match the actual IDs, names, or labels of your form.
