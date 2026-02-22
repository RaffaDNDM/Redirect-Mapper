# Redirect Mapper
**Redirect Mapper** is a Python tool that scans a list of URLs, domains, or IP addresses, follows their redirects using Selenium, and logs the final destination URLs.

# Installation
```bash
pip install -r requirements.txt
```

# Usage
```bash
python redirect_mapper.py <input_file> <output_file> [--visible]
```

![](https://3928478158-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FhjMjdRXwO33Lfo7uCpl6%2Fuploads%2Fgit-blob-6997f0a96a4ebeac71027fdadffd68e8c4a2d634%2Fexample_usage.png?alt=media)

## Arguments

| **CLI Argument** | **Description** |
| ---------------- | --------------- |
| `<input_file>` | Path to a text file containing URLs/domains/IPs (one per line) |
| `<output_file>` | Path to the CSV file where results will be saved |
| `--visible` | Run the browser in visible mode (by default the browser runs in invisible mode) |


## Input file (`input.txt`)
```bash
http://www.example.com/
google.com
104.18.26.120
```

## Output CSV (`output.csv`):
```bash
Original Input,Normalized URL,Final URL,Redirected Domain/IP
http://www.example.com/,http://www.example.com/,https://www.example.com/,www.example.com
google.com,http://google.com,https://www.google.com/,www.google.com
104.18.26.120,http://104.18.26.120,http://104.18.26.120/,104.18.26.120
```
