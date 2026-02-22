import os
import ipaddress
import argparse
from urllib.parse import urlparse

import pyfiglet
from pyparsing import line
from requests import options
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from termcolor import colored
from alive_progress import alive_bar

redirected_domains = set()

# ----------- Helpers -----------

def is_ip(value):
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def normalize_input(value):
    value = value.strip()
    if not value:
        return None

    parsed = urlparse(value)

    # If already full URL
    if parsed.scheme and parsed.netloc:
        return value

    # If looks like domain or IP (no scheme)
    if "." in value or is_ip(value):
        return f"http://{value}"

    return None


# ----------- Argument Parser -----------

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Scan URLs/domains from a file and detect final redirect destinations.",
        epilog="Example: python redirect_mapper.py input.txt output.csv",
    )

    parser.add_argument(
        "input_file",
        help="Path to input file containing domains/URLs (one per line)"
    )

    parser.add_argument(
        "output_file",
        help="Path to output CSV file"
    )

    parser.add_argument(
        "--visible",
        action="store_true",
        help="Run browser in visible mode (disable headless)"
    )

    return parser.parse_args()


# ----------- File Validation -----------

def validate_files(input_file, output_file):
    if not os.path.isfile(input_file):
        print(colored(f"Error: Input file '{input_file}' does not exist.", "red"))
        exit(1)

    if not os.access(input_file, os.R_OK):
        print(colored(f"Error: Input file '{input_file}' is not readable.", "red"))
        exit(1)

    # Check if output file directory exists
    output_dir = os.path.dirname(os.path.abspath(output_file))
    if not os.path.isdir(output_dir):
        print(colored(f"Error: Output directory '{output_dir}' does not exist.", "red"))
        exit(1)


# ----------- Main -----------

def main():
    print(colored(pyfiglet.figlet_format("Redirect Mapper", font="slant"), "green"))
    args = parse_arguments()
    validate_files(args.input_file, args.output_file)

    # ----------- Chrome Config -----------

    options = Options()
    if not args.visible:
        options.add_argument("--headless=new")

    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--log-level=3")
    options.add_argument("--silent") 

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    # Hide webdriver flag
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )

    # Realistic user agent
    driver.execute_cdp_cmd(
        "Network.setUserAgentOverride",
        {
            "userAgent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        },
    )

    try:
        with open(args.input_file, "r") as f, open(args.output_file, "w") as output_file:
            output_file.write("Original Input,Normalized URL,Final URL,Redirected Domain/IP\n")
            lines = [line for line in f if line.strip()]

            with alive_bar(len(lines)) as bar:
                for line in lines:
                    raw_input_value = line.strip()
                    if not raw_input_value:
                        continue

                    url = normalize_input(raw_input_value)
                    if not url:
                        print(colored(f"Skipping invalid input: '{raw_input_value}'", "yellow"))
                        bar.text = f"Skipping invalid input: {raw_input_value}"                        
                        bar()
                        continue

                    bar.text = f"Checking {raw_input_value} -> {url}"

                    try:
                        driver.get(url)

                        WebDriverWait(driver, 10).until(
                            lambda d: d.execute_script("return document.readyState") == "complete"
                        )

                        final_url = driver.current_url
                        parsed = urlparse(final_url)
                        hostname = parsed.hostname

                        if hostname:
                            hostname = hostname.lower()
                            redirected_domains.add(hostname)
                            output_file.write(
                                f"{raw_input_value},{url},{final_url},{hostname}\n"
                            )

                    except Exception as e:
                        bar.text = f"Error processing {raw_input_value}: {e}"
                    
                    bar()

        print(colored("\nUNIQUE redirected domains:", "yellow"))
        for d in sorted(redirected_domains):
            print(d)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()