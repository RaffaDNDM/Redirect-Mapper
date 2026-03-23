import os
import ipaddress
import argparse
import socket
import signal
import sys
from urllib.parse import urlparse
from multiprocessing import Pool, cpu_count, Process
from multiprocessing import Queue
import pyfiglet
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from termcolor import colored
from alive_progress import alive_bar
import imagehash
from PIL import Image
import io
import csv

driver = None
PROXY = None
stop_requested = False

# -------- SIGNAL HANDLER --------
def handle_sigint(signum, frame):
    global stop_requested
    print("\n[!] Ctrl+C detected — stopping gracefully...")
    stop_requested = True


# -------- HELPERS --------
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


# -------- SELENIUM WORKER --------
def init_worker(proxy=None, insecure=False):
    global driver
    global PROXY
    PROXY = proxy

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-extensions")
    options.add_argument("--blink-settings=imagesEnabled=false")
    options.add_argument("--window-size=1366,768")

    if insecure:
        options.add_argument("--ignore-certificate-errors")
        options.set_capability("acceptInsecureCerts", True)

    if PROXY:
        options.add_argument(f"--proxy-server={PROXY}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.implicitly_wait(2)


# -------- SCREENSHOT HASH --------
def phash_from_driver(driver):
    try:
        png = driver.get_screenshot_as_png()
        img = Image.open(io.BytesIO(png))
        return str(imagehash.phash(img))
    except Exception:
        return "-"


# -------- WORKER --------
def process_url(raw_input):
    global driver, stop_requested
    try:
        url = normalize_input(raw_input)
        if not url:
            return f"{raw_input},-,-,-,-"

        try:
            driver.get(url)
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            final_url = driver.current_url
            page_hash = phash_from_driver(driver)
            parsed = urlparse(final_url)
            hostname = parsed.hostname
            ip = resolve_ip(hostname) if hostname else "-"
            return f"{raw_input},{url},{final_url},{ip},{page_hash}"
        except Exception:
            return f"{raw_input},{url if url else '-'},-,-,-"

    except KeyboardInterrupt:
        stop_requested = True


def writer_loop(queue, output_file, state_file, remaining):
    while True:
        try:
            item = queue.get()
        except (EOFError, KeyboardInterrupt):
            break

        if item == "STOP":
            break

        out_line = item + "\n"

        with open(output_file, "a") as out:
            out.write(out_line)

        original = item.split(",")[0]

        if original in remaining:
            remaining.remove(original)

        with open(state_file, "w") as f:
            for r in remaining:
                f.write(r + "\n")


def add_clusters(csv_file, threshold):
    rows = []
    clusters = []
    cluster_id = 0

    with open(csv_file) as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        for r in reader:
            if r["pHash"] != "-":
                r["_hash"] = imagehash.hex_to_hash(r["pHash"])
            else:
                r["_hash"] = None
            rows.append(r)

    for row in rows:
        h = row["_hash"]

        if h is None:
            row["Cluster ID"] = -1
            continue

        assigned = False

        for cid, chash in clusters:
            if h - chash <= threshold:
                row["Cluster ID"] = cid
                assigned = True
                break

        if not assigned:
            cluster_id += 1
            clusters.append((cluster_id, h))
            row["Cluster ID"] = cluster_id

    new_fields = fieldnames + ["Cluster ID"]

    with open(csv_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=new_fields)
        writer.writeheader()

        for r in rows:
            r.pop("_hash")
            writer.writerow(r)

    print(f"[+] Clustering complete ({cluster_id} clusters)")

# -------- ARGUMENTS --------
def parse_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_file")
    parser.add_argument("output_file")
    parser.add_argument("--proxy", default=None)
    parser.add_argument("--num", default=cpu_count())
    parser.add_argument("--threshold", default=10)
    parser.add_argument("--insecure", action="store_true")
    return parser.parse_args()

# -------- MAIN --------
def main():
    global stop_requested
    #signal.signal(signal.SIGINT, handle_sigint)
    args = parse_arguments()

    try:
        num_processes = int(args.num)
    except:
        print("Invalid number of processes")
        sys.exit(1)

    num_processes = min(num_processes, cpu_count())

    print(colored(pyfiglet.figlet_format("Redirect Mapper", font="slant"), "green"))

    state_file = args.input_file + ".state"

    # Resume logic
    if os.path.exists(state_file):
        print(colored("Resuming previous scan", "yellow"))
        with open(state_file) as f:
            lines = [l.strip() for l in f if l.strip()]
    else:
        with open(args.input_file) as f:
            lines = [l.strip() for l in f if l.strip()]

    queue = Queue()
    remaining = lines[:]

    header = "Original Input,Normalized URL,Final URL,Final IP,pHash\n"
    if not os.path.exists(args.output_file):
        with open(args.output_file, "w") as f:
            f.write(header)

    writer = Process(
        target=writer_loop,
        args=(queue, args.output_file, state_file, remaining)
    )
    writer.start()

    with Pool(
        num_processes,
        initializer=init_worker,
        initargs=(args.proxy, args.insecure)
    ) as pool:

        with alive_bar(len(lines)) as bar:
            try:
                for result in pool.imap_unordered(process_url, lines):
                    if stop_requested:
                        break
                    queue.put(result)
                    bar()

            except KeyboardInterrupt:
                stop_requested = True

    # Stop writer process
    queue.put("STOP")
    writer.join()

    if stop_requested:
        print(colored(f"Scan stopped by user. {len(remaining)} URLs remaining saved to state file.", "yellow"))
    else:
        if os.path.exists(state_file):
            os.remove(state_file)

        print(colored("Scan completed successfully.", "green"))
        
        print("[*] Computing perceptual hash clusters...")
        add_clusters(args.output_file, args.threshold)

if __name__ == "__main__":
    main()