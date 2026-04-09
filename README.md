# Redirect Mapper

**Redirect Mapper** is a Python tool that scans a list of URLs, domains, or IP addresses, follows redirects using **Selenium**, and records the final destination along with additional metadata such as the resolved IP address and a **perceptual hash (pHash)** of the rendered page.

The tool is designed for **large-scale redirect analysis**, **security research**, and **web infrastructure investigation**.

After the scan completes, Redirect Mapper automatically **groups visually similar pages using perceptual hash clustering**, helping identify shared templates, parked domains, phishing kits, or CDN error pages.

# Workflow
![](https://3928478158-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FhjMjdRXwO33Lfo7uCpl6%2Fuploads%2Fgit-blob-484d7e57f03b0bff2fb35cffed4b9fab6162b0dd%2Fworkflow.png?alt=media)

# Installation

```bash
pip install -r requirements.txt
```


# Usage

```bash
python redirect_mapper.py <input_file> <output_file> [--proxy PROXY] [--num N] [--threshold T] [--insecure]
```

Example:

```bash
python redirect_mapper.py input.txt results.csv
```


# Arguments

| CLI Argument    | Description                                                    |
| --------------- | -------------------------------------------------------------- |
| `<input_file>`  | Text file containing URLs/domains/IPs (one per line)           |
| `<output_file>` | CSV file where results will be saved                           |
| `--proxy`       | Optional HTTP proxy (example: `http://127.0.0.1:8080`)         |
| `--num`         | Number of worker processes (default: number of CPU cores)      |
| `--threshold`   | pHash similarity threshold used for clustering (default: `10`) |
| `--insecure`    | Accept insecure SSL certificates and bypass HTTPS errors       |


# Input File (`input.txt`)

```text
http://www.example.com/
example.com
https://dgsabcds.com
google.com
104.18.26.120
```

The tool automatically normalizes domains and IP addresses into valid URLs.


# Output CSV (`results.csv`)

After the scan completes, the CSV file will contain redirect information and **visual similarity clusters**.

```csv
Original Input,Normalized URL,Final URL,Final IP,pHash,Cluster ID
https://dgsabcds.com,https://dgsabcds.com,-,-,-,-1
104.18.26.120,http://104.18.26.120,http://104.18.26.120/,104.18.26.120,951ce01f71cfc6c1,1
http://www.example.com/,http://www.example.com/,https://www.example.com/,104.18.27.120,bc3c1cc3c3c3c363,2
google.com,http://google.com,https://www.google.com/,142.251.156.119,c2bab82aba23a2cf,3
example.com,http://example.com,https://example.com/,104.18.26.120,bc3c1cc3c3c3c363,2
```

### Column Description

| Column         | Description                                     |
| -------------- | ----------------------------------------------- |
| Original Input | Input value from the input file                 |
| Normalized URL | URL after automatic normalization               |
| Final URL      | Final destination after following redirects     |
| Final IP       | Resolved IP address of the final host           |
| pHash          | Perceptual hash of the rendered page screenshot |
| Cluster ID     | Group identifier for visually similar pages     |

Rows with `Cluster ID = -1` indicate pages where a screenshot could not be generated.


# Example

Basic scan:

```bash
python redirect_mapper.py input.txt results.csv
```

Using a proxy:

```bash
python redirect_mapper.py input.txt results.csv --proxy http://127.0.0.1:8080
```

Using multiple workers and accepting insecure certificates:

```bash
python redirect_mapper.py input.txt results.csv --num 8 --insecure
```

Adjust clustering sensitivity:

```bash
python redirect_mapper.py input.txt results.csv --threshold 8
```

Lower thresholds produce **stricter similarity groups**, while higher values group **more loosely similar pages**.


# Pause / Resume

If the script is interrupted using **CTRL+C**, it will save the remaining URLs into a state file.

Example command:

```bash
python redirect_mapper.py /path/to/input.txt /path/to/results.csv
```

If interrupted, the tool creates:

```
/path/to/input.txt.state
```

This file contains all URLs that were **not processed yet**.

When running the same command again:

```bash
python redirect_mapper.py /path/to/input.txt /path/to/results.csv
```

Redirect Mapper will automatically detect the `.state` file and **resume the scan from the remaining URLs**.


# Perceptual Hash
A **Perceptual Hash (pHash)** is a technique used to generate a **compact fingerprint of an image based on its visual appearance**, rather than its exact binary representation.

Unlike cryptographic hashes (e.g., SHA256 or MD5), perceptual hashes are designed so that **visually similar images produce similar hashes**.

This makes them useful for detecting:

* visually identical pages
* parked domain templates
* phishing kits
* CDN/WAF error pages
* duplicate landing pages

Redirect Mapper computes the pHash of a **browser screenshot of the rendered page**.

At the end of the scan, pages are automatically **clustered by perceptual similarity**.

## How Perceptual Hash (pHash) Is Computed

1. **Convert the Image to Grayscale**

   * Remove color information since perceptual similarity depends mostly on **structure and intensity**.
   * Example: `RGB screenshot → grayscale image`

2. **Resize the Image**

   * Reduce the image to a small, fixed size (commonly **32×32 pixels**) to capture global structure and ignore fine details.
   * Example: `Original screenshot → 32×32 grayscale image`

3. **Apply Discrete Cosine Transform (DCT)**

   * Transform the image from the spatial domain to the **frequency domain**.
   * Low-frequency components capture **overall shapes and layout**, while high-frequency components capture small details like text noise.

4. **Keep Only Low-Frequency Components**

   * Select the top-left **8×8 block** of the DCT matrix (64 values) to represent the page’s visual structure.
   * This step discards high-frequency noise and small variations.

5. **Compute the Median Value**

   * Calculate the median of the 64 DCT values.
   * This median acts as a threshold to differentiate light vs dark areas in the block.

6. **Generate the Binary Hash**

   * Compare each DCT value to the median:

     * `value > median → 1`
     * `value ≤ median → 0`
   * This produces a **64-bit binary hash** representing the visual fingerprint.

7. **Convert Binary Hash to Hexadecimal**

   * For compact storage, the 64-bit binary hash is converted to hexadecimal.
   * Example: `1010100011010011... → 3a7bd3e2360a...`

## Distance Metric
Redirect Mapper compares screenshots using the **Hamming distance** between perceptual hashes (pHash).

The Hamming distance measures **how many bits differ between two binary values** of equal length.

Since pHash is a **64-bit hash**, the distance ranges from:

```bash
0 → identical hashes
64 → completely different hashes
```

Formally:

```bash
HammingDistance(a, b) = number of bit positions where a ≠ b
```

> **Example**
> Two hashes:
> 
> ```
> Hash A: 101010001011
> Hash B: 101110001001
> ```
> 
> Comparing the bits:
> 
> ```
> 101010001011
> 101110001001
>    ^      ^
> ```
> 
> Two bits differ, therefore:
> 
> ```
> Hamming distance = 2
> ```

## Threshold
Since **pHash** is a **64-bit hash**, the distance ranges from `0` to `64`.

| Distance   | Meaning                                         |
| ---------- | ----------------------------------------------- |
| `0`        | Identical screenshots                           |
| `1–5`      | Almost identical pages                          |
| `6–10`     | Very similar layout or template (default: `10`) |
| `11–15`    | Some visual similarity                          |
| `>15`      | Likely different pages                          |

You can adjust the `--threshold` parameter to control cluster strictness. Lower values group only nearly identical pages; higher values allow more loosely similar pages to be clustered together.

# Features

* Automatic URL normalization for domains and IPs
* Browser-based redirect following using **Selenium**
* Final destination IP resolution
* Screenshot-based **Perceptual Hash (pHash) generation**
* Automatic **visual similarity clustering**
* Multiprocessing support for high-speed scanning
* Optional HTTP proxy support
* Optional insecure SSL handling
* Headless Chrome for fast automated browsing
* Automatic **pause and resume support**