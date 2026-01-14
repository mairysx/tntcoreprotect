import asyncio
import random
import string
import logging
from fake_useragent import UserAgent
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Default target URL
TARGET_URL = "https://dashboard.fastrouter.ai?ref=GPB22877MH"

# Initialize UserAgent rotator
ua = UserAgent()

def generate_random_email():
    """Generates a random email address."""
    username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
    domain = ''.join(random.choices(string.ascii_lowercase, k=5))
    return f"{username}@{domain}.com"

def generate_random_password():
    """Generates a random strong password."""
    chars = string.ascii_letters + string.digits + "!@#$%"
    return ''.join(random.choices(chars, k=12))

async def register_account(instance_id, url):
    """
    Registers a single account using a random User-Agent.
    """
    user_agent = ua.random
    email = generate_random_email()
    password = generate_random_password()

    logging.info(f"[{instance_id}] Starting registration.")
    logging.info(f"[{instance_id}] User-Agent: {user_agent}")
    logging.info(f"[{instance_id}] Email: {email}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True) # Set headless=False to see the browser
        context = await browser.new_context(user_agent=user_agent)
        page = await context.new_page()

        try:
            logging.info(f"[{instance_id}] Navigating to {url}")
            await page.goto(url)

            # --- SIGNUP FLOW ---
            # NOTE: These selectors are guesses based on common Clerk/React patterns.
            # You may need to inspect the page and update these selectors.

            # Look for common "Sign Up" indicators if not immediately on a form
            # Sometimes the referral link goes to a landing page.
            if await page.get_by_role("link", name="Sign up").count() > 0:
                 await page.get_by_role("link", name="Sign up").click()

            logging.info(f"[{instance_id}] Attempting to fill signup form...")

            # Try to find email input
            # Clerk often uses name="emailAddress" or label "Email address"
            email_input = page.get_by_label("Email address")
            if await email_input.count() == 0:
                 email_input = page.locator('input[name="emailAddress"]')
            if await email_input.count() == 0:
                 email_input = page.locator('input[type="email"]')

            await email_input.fill(email)

            # Try to find password input
            password_input = page.get_by_label("Password")
            if await password_input.count() == 0:
                password_input = page.locator('input[name="password"]')
            if await password_input.count() == 0:
                password_input = page.locator('input[type="password"]')

            await password_input.fill(password)

            # Submit button
            # Clerk often uses "Continue" or "Sign up"
            submit_btn = page.get_by_role("button", name="Continue")
            if await submit_btn.count() == 0:
                submit_btn = page.get_by_role("button", name="Sign up")

            await submit_btn.click()
            logging.info(f"[{instance_id}] Signup form submitted.")

            # Wait for navigation or next step (e.g., verification code or card)
            # This is where it gets tricky without email access for verification codes.
            # If email verification is required, this script will stop here unless we plug in a mail reader.

            await page.wait_for_timeout(5000) # Wait a bit for transition

            # --- CARD ADDITION FLOW ---
            logging.info(f"[{instance_id}] Checking for payment/card fields...")

            # Assuming Stripe Elements (iframe)
            # This is hard to genericize, but often it's an iframe with name containing 'stripe'

            # Simple check for any card input
            card_frame = None
            for frame in page.frames:
                if "stripe" in frame.url:
                    card_frame = frame
                    break

            if card_frame:
                logging.info(f"[{instance_id}] Found Stripe frame.")
                await card_frame.locator('input[name="cardnumber"]').fill("4242424242424242")
                await card_frame.locator('input[name="exp-date"]').fill("12/34")
                await card_frame.locator('input[name="cvc"]').fill("123")
                await card_frame.locator('input[name="postal"]').fill("12345")
            else:
                # Try generic inputs if not in iframe
                card_input = page.locator('input[name="cardNumber"]')
                if await card_input.count() > 0:
                    await card_input.fill("4242424242424242")
                    # Fill other fields similarly...
                    logging.info(f"[{instance_id}] Filled generic card input.")
                else:
                    logging.warning(f"[{instance_id}] No card input found or page structure unknown.")

            # Take a screenshot for debugging
            await page.screenshot(path=f"screenshot_{instance_id}.png")
            logging.info(f"[{instance_id}] Screenshot saved.")

        except PlaywrightTimeoutError:
            logging.error(f"[{instance_id}] Timeout error. The page might have loaded too slowly or selectors didn't match.")
        except Exception as e:
            logging.error(f"[{instance_id}] An error occurred: {e}")
        finally:
            await context.close()
            await browser.close()

async def run_load_test(num_accounts=1, concurrency=1, url=TARGET_URL):
    logging.info(f"Starting load test with {num_accounts} accounts, concurrency {concurrency}.")
    semaphore = asyncio.Semaphore(concurrency)

    async def worker(i):
        async with semaphore:
            await register_account(i, url)

    tasks = [worker(i) for i in range(num_accounts)]
    await asyncio.gather(*tasks)
    logging.info("Load test completed.")

if __name__ == "__main__":
    # You can adjust these numbers
    NUM_ACCOUNTS = 5
    CONCURRENCY = 2

    # Check if we are running in the blocked environment
    import sys
    if len(sys.argv) > 1:
        TARGET_URL = sys.argv[1]

    asyncio.run(run_load_test(NUM_ACCOUNTS, CONCURRENCY, TARGET_URL))
