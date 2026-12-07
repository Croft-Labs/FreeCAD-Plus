"""Render a standalone Qt design fixture, never a running CAD document."""
import os
from pathlib import Path
import subprocess
import sys

worktree, output = map(Path, sys.argv[1:3])
environment = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_QPA_FONTDIR='C:/Windows/Fonts',
                   PYTHONDONTWRITEBYTECODE='1')
startup = subprocess.STARTUPINFO()
startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow = 0
subprocess.run([sys.executable, str(worktree / 'preview.py'), str(output)],
               env=environment, check=True, timeout=40, startupinfo=startup)
