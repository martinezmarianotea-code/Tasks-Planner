"""Create a terminal desktop launcher inside this checkout; never install globally."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def value(text):return str(text).replace('\\','\\\\').replace('\n','\\n').replace('\t','\\t')
def argument(text):
 text=str(text).replace('%','%%')
 # Exec parsing has both desktop-string and argument escaping layers.
 return '"'+text.replace('\\','\\\\\\\\').replace('"','\\\\\\"').replace('$','\\\\$').replace('`','\\\\`')+'"'
content='\n'.join(['[Desktop Entry]','Version=1.0','Type=Application','Name=Tasks Planner','Comment=Iniciar Tasks Planner en una terminal (misma cuenta de la nube)','Exec=python3 '+argument(ROOT/'scripts/dev.py')+' --mode cloud','Path='+value(ROOT),'Icon='+value(ROOT/'web/icon.svg'),'Terminal=true','TryExec=python3','StartupNotify=false','Categories=Development;','Actions=Endpoints;Local;','','[Desktop Action Endpoints]','Name=Ver endpoints','Exec=python3 '+argument(ROOT/'scripts/api-info.py')+' --wait','','[Desktop Action Local]','Name=Iniciar modo SQLite privado','Exec=python3 '+argument(ROOT/'scripts/dev.py')+' --mode local',''])
output=ROOT/'Tasks-Planner.desktop';output.write_text(content);output.chmod(0o755)
print('Lanzador creado: Tasks-Planner.desktop · Abre terminal y sirve solo en 127.0.0.1.')
