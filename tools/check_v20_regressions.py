"""Run established viewer regressions against the new source and public class."""
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
names = (sys.argv[1],) if len(sys.argv)>1 else ('check_theme_contrast.py','check_playlist_navigation.py','check_slideshow_toolbar.py','check_extended_formats.py')
for name in names:
    if name not in ('check_theme_contrast.py','check_playlist_navigation.py','check_slideshow_toolbar.py','check_extended_formats.py'):
        raise ValueError(name)
    print('RUN:',name,flush=True)
    subprocess.run([sys.executable,str(ROOT/'tools'/name)],cwd=ROOT,check=True)
