"""Fetch a seeded sample of the photos in a large remote zip without downloading the zip (HTTP ranges).

    python scripts/download/sample_remote_zip.py URL OUT_DIR N

Used for the two never-seen farms in ml/evaluation/new_farms.py:
    https://zenodo.org/api/records/22999610/files/Healthy_Sugarcane_Leaves.zip/content   dataset/raw/source_9_pyricane/Healthy        200
    https://zenodo.org/api/records/18930856/files/Sugarcane%20Leaf%20Dataset.zip/content  dataset/raw/source_8_mandya_vcfarm/sample  200
"""
import hashlib
import io
import random
import sys
import time
import urllib.request
import zipfile
from pathlib import Path


class RemoteFile(io.RawIOBase):
    def __init__(self, url: str):
        self.url, self.pos = url, 0
        self.size = int(self._get(0, 0).headers["Content-Range"].split("/")[1])

    def _get(self, first: int, last: int):
        return urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={first}-{last}"}), timeout=40)

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.size)[whence] + offset
        return self.pos

    def readinto(self, buf):
        if self.pos >= self.size or not len(buf):
            return 0
        for attempt in range(8):
            try:
                data = self._get(self.pos, min(self.pos + len(buf), self.size) - 1).read()
                break
            except OSError:
                if attempt == 7:
                    raise
                time.sleep(2)
        buf[:len(data)] = data
        self.pos += len(data)
        return len(data)


def main() -> None:
    url, out, n = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
    z = zipfile.ZipFile(io.BufferedReader(RemoteFile(url), 1 << 20))
    names = sorted(i.filename for i in z.infolist() if i.filename.lower().endswith((".jpg", ".jpeg", ".png")) and "__MACOSX" not in i.filename)
    random.Random(42).shuffle(names)
    out.mkdir(parents=True, exist_ok=True)
    for name in names[:n]:
        f = out / (hashlib.sha1(name.encode()).hexdigest()[:10] + ".jpg")
        if not f.exists():
            f.write_bytes(z.read(name))  # zipfile checks the CRC
    print(f"{min(n, len(names))} of {len(names)} photos in {out}")


if __name__ == "__main__":
    main()
