import os
import ipaddress
import argparse
import socket
import hashlib
from urllib.parse import urlparse
from multiprocessing import Pool, cpu_count, current_process
import pyfiglet
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from termcolor import colored
from alive_progress import alive_bar

# -------- CONFIG --------
driver = None
PROXY = None

# -------- Helpers --------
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
    if parsed.scheme and parsed.netloc:
        return value
    if "." in value or is_ip(value):
        return f"http://{value}"
    return None

def resolve_ip(hostname):
    try:
        return socket.gethostbyname(hostname)
    except Exception:
        return "-"

def sha256_hash(data):
    try:
        return hashlib.sha256(data.encode("utf-8")).hexdigest()
    except Exception:
        return "-"

# -------- Selenium Worker Initialization --------
def init_worker(proxy=None, insecure=False):
    """
    Initialize a Selenium driver per worker process.
    """
    global driver
    global PROXY
    PROXY = proxy

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-extensions")
    options.add_argument("--blink-settings=imagesEnabled=false")
    options.add_argument("--log-level=3")
    
    if insecure:
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--allow-running-insecure-content")
        options.set_capability("acceptInsecureCerts", True)

    if PROXY:
        options.add_argument(f"--proxy-server={PROXY}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )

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

# -------- Worker Function --------
def process_url(raw_input):
    global driver
    url = normalize_input(raw_input)
    if not url:
        return f"{raw_input},-,-,-,-"
    try:
        driver.get(url)
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        final_url = driver.current_url
        body = driver.page_source
        body_hash = sha256_hash(body)
        parsed = urlparse(final_url)
        hostname = parsed.hostname
        ip = resolve_ip(hostname) if hostname else "-"
        return f"{raw_input},{url},{final_url},{ip},{body_hash}"
    except Exception:
        return f"{raw_input},{url if url else '-'},-,-,-"

# -------- Arguments --------
def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Scan URLs/domains and detect redirect destinations"
    )
    parser.add_argument("input_file", help="Input file containing domains/URLs")
    parser.add_argument("output_file", help="Output CSV file")
    parser.add_argument(
        "--proxy", help="HTTP proxy (example: http://127.0.0.1:8080)", default=None
    )
    parser.add_argument(
        "--num", help="# of processes", default=cpu_count()
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="Accept insecure SSL certificates"
    )
    return parser.parse_args()

# -------- Main --------
def main():
    args = parse_arguments()
    proxy = args.proxy
    
    try:
        num_processes = int(args.num)
    except:
        print("Invalid number of processes")
        exit(1)

    num_processes = min(num_processes, cpu_count())

    print(colored(pyfiglet.figlet_format("Redirect Mapper", font="slant"), "green"))

    # ---- Print parameters used ----
    print(colored("Parameters:", "cyan"))
    print(f"  Input file   : {args.input_file}")
    print(f"  Output file  : {args.output_file}")
    print(f"  Processes    : {num_processes}")
    print(f"  Proxy        : {proxy if proxy else 'None'}")
    print(f"  Insecure SSL : {args.insecure}")
    print()

    if not os.path.isfile(args.input_file):
        print(colored("Input file not found", "red"))
        return

    with open(args.input_file) as f:
        lines = [l.strip() for l in f if l.strip()]

    with open(args.output_file, "w") as out:
        out.write("Original Input,Normalized URL,Final URL,Final IP,SHA256 Body\n")

        # Use Pool with initializer
        with Pool(num_processes, initializer=init_worker, initargs=(proxy, args.insecure)) as pool:
            with alive_bar(len(lines)) as bar:
                for result in pool.imap_unordered(process_url, lines):
                    out.write(result + "\n")
                    bar()

if __name__ == "__main__":
    main()