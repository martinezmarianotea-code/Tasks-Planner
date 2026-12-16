"""Enumerate explicitly local materials without hard-coding a user's filenames."""
from pathlib import Path
ALLOWED={'.pdf','.png','.jpg','.jpeg','.webp','.txt'}
def enumerate_materials(base,limit=1000):
 base=Path(base).resolve()
 if not base.is_dir():return []
 result=[]
 for path in sorted(base.rglob('*')):
  if len(result)>=limit:break
  resolved=path.resolve()
  if path.is_file() and resolved.is_relative_to(base) and path.suffix.lower() in ALLOWED and not any(part.startswith('.') for part in path.relative_to(base).parts):result.append(path.relative_to(base).as_posix())
 return result
