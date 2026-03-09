# Redirect Mapper

**Redirect Mapper** is a Python tool that scans a list of URLs, domains, or IP addresses, follows their redirects using **Selenium**, and records the final destination along with additional metadata such as the resolved IP address and a SHA256 hash of the page body.

It is designed for **large-scale redirect analysis**, security research, and automation tasks.

# Installation

```bash
pip install -r requirements.txt
```

# Usage

```bash
python redirect_mapper.py <input_file> <output_file> [--proxy PROXY] [--num N] [--insecure]
```

![](https://3928478158-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FhjMjdRXwO33Lfo7uCpl6%2Fuploads%2Fgit-blob-b9de897dff47ba1287cddc11f4e00d94043c3bfc%2Fexample_usage.png?alt=media)

## Arguments

| **CLI Argument** | **Description**                                                |
| ---------------- | -------------------------------------------------------------- |
| `<input_file>`   | Path to a text file containing URLs/domains/IPs (one per line) |
| `<output_file>`  | Path to the CSV file where results will be saved               |
| `--proxy`        | Optional HTTP proxy (example: `http://127.0.0.1:8080`)         |
| `--num`          | Number of worker processes (default: number of CPU cores)      |
| `--insecure`     | Accept insecure SSL certificates and bypass HTTPS errors       |

## Input file (`input.txt`)

```bash
http://www.example.com/
google.com
104.18.26.120
```

## Output CSV (`output.csv`)

```bash
Original Input,Normalized URL,Final URL,Final IP,SHA256 Body
http://www.example.com/,http://www.example.com/,https://www.example.com/,93.184.216.34,3a7bd3e2360a...
google.com,http://google.com,https://www.google.com/,142.250.184.36,9c1185a5c5e9...
104.18.26.120,http://104.18.26.120,http://104.18.26.120/,104.18.26.120,7f83b1657ff1...
```

## Example

```bash
python redirect_mapper.py input.txt results.csv
```

Using a proxy:

```bash
python redirect_mapper.py input.txt results.csv --proxy http://127.0.0.1:8080
```

Running with multiple workers and accepting insecure certificates:

```bash
python redirect_mapper.py input.txt results.csv --num 8 --insecure
```

## Features

* Automatically normalizes domains and IPs into valid URLs
* Follows browser redirects using Selenium
* Resolves final destination IP address
* Generates SHA256 hash of the page body
* Multiprocessing support for high-speed scanning
* Optional HTTP proxy support
* Optional insecure SSL handling for misconfigured HTTPS sites
* Headless Chrome for fast automated browsing