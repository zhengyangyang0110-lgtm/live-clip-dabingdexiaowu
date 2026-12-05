"""Download the optional OFL-licensed Ma Shan Zheng font from Google Fonts."""
import argparse
import hashlib
import tempfile
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/google/fonts/406197b91ff39a93061c2c2eeaee67ddf2ae1f0d/ofl/mashanzheng/MaShanZheng-Regular.ttf"
SHA = "6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    dest = parser.parse_args().directory / "MaShanZheng-Regular.ttf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        if hashlib.sha256(dest.read_bytes()).hexdigest() != SHA:
            parser.exit(1, "同名文件与发行字体不同，请另选目录。\n")
    else:
        with urllib.request.urlopen(URL, timeout=45) as source:
            blob = source.read()
        if hashlib.sha256(blob).hexdigest() != SHA:
            parser.exit(1, "字体校验失败。\n")
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temp:
            temp.write(blob)
        Path(temp.name).replace(dest)
    print(dest.resolve())
