from pathlib import Path
from base64 import b64decode
from bench import sha
for v,digest in [(1,'67053ed6b0c4b2ff0cead4dc469b2dd30847264b28164ef5e5263d5cf1258c6e'),(4,'0c92063c6838d9ad8af50aaefea9a166b5bb41a2bfa2bc6327d7db320849bc78')]:
    b=b64decode(Path(f'memo{v}.b64').read_bytes())
    if sha(b)!=digest: raise ValueError('binary mismatch')
    Path(f'memo{v}.so').write_bytes(b)
