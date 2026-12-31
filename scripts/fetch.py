"""Download the contracts (18 MB) and the lawyers' answers (4 MB) into data/, and check they are the files that were measured."""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
FILES = {
    "data.zip": ("https://raw.githubusercontent.com/TheAtticusProject/cuad/main/data.zip", "f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a"),
    "master_clauses.csv": ("https://huggingface.co/datasets/theatticusproject/cuad/resolve/main/CUAD_v1/master_clauses.csv", "4da237bec677bf5b02212d523857cd57a801adde60e8021de063c8cc06823720"),
}
DATA.mkdir(exist_ok=True)
for name, (url, want) in FILES.items():
    raw = urllib.request.urlopen(url).read()
    assert hashlib.sha256(raw).hexdigest() == want, f"{name} is not the file that was measured"
    (DATA / name).write_bytes(raw)
    print(name, len(raw))
zipfile.ZipFile(io.BytesIO((DATA / "data.zip").read_bytes())).extract("CUADv1.json", DATA / "zip")
