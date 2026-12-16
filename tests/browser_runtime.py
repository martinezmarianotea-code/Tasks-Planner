"""Use Playwright's installed browser, with an optional explicit local override."""
import os
from pathlib import Path
def chromium_path(playwright):
 explicit=os.environ.get('PLANNER_CHROMIUM')
 if explicit:return explicit
 expected=Path(playwright.chromium.executable_path)
 if expected.is_file():return str(expected)
 # A shared developer machine may already have a newer compatible Chromium cache.
 candidates=list((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux64/chrome'))
 if candidates:return str(max(candidates,key=lambda path:int(path.parts[-3].split('-')[-1])))
 raise RuntimeError('Instala Chromium con: python3 -m playwright install chromium')
