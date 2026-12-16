"""Only temporary fixtures; never enumerate the user's real materials directory."""
from pathlib import Path
import sys,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.local_materials import enumerate_materials
with tempfile.TemporaryDirectory(prefix='planner-materials-') as temporary:
 root=Path(temporary);base=root/'materials';base.mkdir();(base/'sample.pdf').write_bytes(b'fixture');(base/'hidden.key').write_text('not public');(base/'.private').mkdir();(base/'.private'/'secret.pdf').write_bytes(b'fixture')
 outside=root/'outside.pdf';outside.write_bytes(b'fixture');(base/'escape.pdf').symlink_to(outside)
 assert enumerate_materials(base)==['sample.pdf']
 assert enumerate_materials(root/'missing')==[]
print('Local materials OK: allowed extensions, hidden files and symlink escape protection; temporary fixtures only.')
