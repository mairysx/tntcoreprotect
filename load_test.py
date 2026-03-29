import asyncio
import random
import string
import logging
from fake_useragent import UserAgent
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Default target URL
TARGET_URL = "https://console.meshive.ai/signup?ref=4bc4a166"

# Initialize UserAgent rotator
ua = UserAgent()

def generate_random_name():
    """Generates a random name."""
    first = ''.join(random.choices(string.ascii_letters, k=6))
    last = ''.join(random.choices(string.ascii_letters, k=8))
    return f"{first.capitalize()} {last.capitalize()}"

def generate_random_email():
    """Generates a random email address."""
    username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
    domain = ''.join(random.choices(string.ascii_lowercase, k=5))
    return f"{username}@{domain}.com"

def generate_random_password():
    """Generates a random strong password."""
    chars = string.ascii_letters + string.digits + "!@#$%"
    return ''.join(random.choices(chars, k=12)) + "1A!"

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
            logging.info(f"[{instance_id}] Attempting to fill signup form...")

            # Wait a bit for the page to load fully
            await page.wait_for_timeout(3000)

            # Fill name
            name_input = page.locator('input[type="text"]').first
            if await name_input.count() > 0:
                await name_input.fill(generate_random_name())

            # Fill email
            email_input = page.locator('input[type="email"]').first
            if await email_input.count() > 0:
                await email_input.fill(email)

            # Fill password
            password_input = page.locator('input[type="password"]').first
            if await password_input.count() > 0:
                await password_input.fill(password)

            # Submit button
            submit_btn = page.locator('button:has-text("Sign up")').first
            if await submit_btn.count() > 0:
                await submit_btn.click()
            else:
                # Fallback if "Sign up" button text is slightly different
                submit_btn = page.get_by_role("button", name="Sign up")
                if await submit_btn.count() > 0:
                    await submit_btn.click()

            logging.info(f"[{instance_id}] Signup form submitted.")

            # Wait for navigation or next step
            await page.wait_for_timeout(5000) # Wait a bit for transition

            # Since Meshive requires email verification, we are done with this step.
            logging.info(f"[{instance_id}] Finished signup. Requires email verification.")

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
    NUM_ACCOUNTS = 100
    CONCURRENCY = 10

    # Check if we are running in the blocked environment
    import sys
    if len(sys.argv) > 1:
        TARGET_URL = sys.argv[1]

    asyncio.run(run_load_test(NUM_ACCOUNTS, CONCURRENCY, TARGET_URL))
