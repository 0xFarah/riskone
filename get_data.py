# Downloads the joined VCDB file into data/.
# The file is big and public, so it is not committed to git (see .gitignore).
import os
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/vz-risk/VCDB/master/data/joined/vcdb.json.zip"
OUT_DIR = "data"
OUT_FILE = os.path.join(OUT_DIR, "vcdb.json.zip")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Downloading", URL)
    try:
        urllib.request.urlretrieve(URL, OUT_FILE)
    except Exception as e:
        # No fallback on purpose. I do not want to make up incidents.
        print("Download failed:", e)
        print("Stopping. No data was created.")
        sys.exit(1)
    size_mb = os.path.getsize(OUT_FILE) / 1024 / 1024
    print("Saved", OUT_FILE, "(%.1f MB)" % size_mb)


if __name__ == "__main__":
    main()
