"""Build a portable source + consistent data ZIP. Excludes keys, caches and environments."""
import argparse
import io
import json
import sys
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.storage import backup

ROOT=Path(__file__).resolve().parents[1]

def package(destination):
    destination=Path(destination).resolve();destination.parent.mkdir(parents=True,exist_ok=True)
    prefix='MaterZero_Studio'
    data=backup(ROOT)
    with zipfile.ZipFile(data) as snapshot:version=json.loads(snapshot.read('BACKUP.json'))['gdd']
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as output:
        for folder in ['studio','templates','static','scripts','tests']:
            for path in sorted((ROOT/folder).rglob('*')):
                if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc','.lock'):
                    output.write(path,prefix+'/'+path.relative_to(ROOT).as_posix())
        for name in dict.fromkeys(['README.md','run.py','requirements.txt','requirements-dev.txt','start_windows.bat','start_macos_linux.sh','.gitignore',f'MaterZero_GDD_v{version}.md']):
            output.write(ROOT/name,prefix+'/'+name)
        with zipfile.ZipFile(data) as contents:
            for item in contents.infolist():output.writestr(prefix+'/'+item.filename,contents.read(item.filename))
    print(str(destination),destination.stat().st_size,'bytes')
    return destination

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default=str(ROOT.parent/'MATERZERO_Studio_GDD_0.2.0.zip'))
    args=parser.parse_args();package(args.output)
