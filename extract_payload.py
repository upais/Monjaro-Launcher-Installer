"""Recover the three original payloads byte-for-byte from the distributed APK."""
import hashlib,json,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
dest=root/'payload'
dest.mkdir(exist_ok=True)
with zipfile.ZipFile(sys.argv[1]) as apk:
 for name,expected in json.loads((root/'meta.json').read_text()).values():
  data=apk.read('assets/'+name)
  if hashlib.sha256(data).hexdigest()!=expected:raise ValueError(name)
  file=dest/name
  if file.exists() and file.read_bytes()!=data:raise FileExistsError(file)
  file.write_bytes(data)
  print(name,expected)
