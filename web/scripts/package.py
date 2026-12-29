"""Build a portable source + consistent data ZIP. Excludes keys, caches and environments.

[hotfix] Снимок GDD (`MaterZero_GDD_v<version>.md`) может отсутствовать для текущей
версии БД (в репозитории лежит снимок только v0.1.0): сборка не должна падать
посреди ZIP. Используется существующий снимок, если точного нет; если снимков
нет вовсе — сборка продолжается без него с предупреждением. Выход пишется во
временный файл и заменяет целевой только после успешной записи: частичный ZIP
при ошибке не остаётся.
"""
import argparse
import io
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio.storage import backup

ROOT=Path(__file__).resolve().parents[1]
CODE_FOLDERS=['studio','templates','static','scripts','tests']
CODE_FILES=['README.md','run.py','requirements.txt','requirements-dev.txt','start_windows.bat','start_macos_linux.sh','.gitignore']


def _snapshot_name(root,version):
    exact=f'MaterZero_GDD_v{version}.md'
    if (root/exact).is_file():return exact
    existing=sorted(p.name for p in root.glob('MaterZero_GDD_v*.md'))
    if existing:
        print(f'Предупреждение: снимок {exact} отсутствует, используется {existing[-1]}.',file=sys.stderr)
        return existing[-1]
    print(f'Предупреждение: снимок GDD ({exact}) не найден, сборка без него.',file=sys.stderr)
    return None


def package(destination):
    destination=Path(destination).resolve();destination.parent.mkdir(parents=True,exist_ok=True)
    prefix='MaterZero_Studio'
    data=backup(ROOT)
    with zipfile.ZipFile(io.BytesIO(data.getvalue())) as snapshot:version=json.loads(snapshot.read('BACKUP.json'))['gdd']
    # Собираем список входов до открытия выходного файла: отсутствующий обязательный
    # файл кода — ошибка до записи, а не битый ZIP после частичной сборки.
    entries=[]
    for folder in CODE_FOLDERS:
        for path in sorted((ROOT/folder).rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc','.lock'):
                entries.append((path,prefix+'/'+path.relative_to(ROOT).as_posix()))
    names=list(CODE_FILES)
    snapshot_name=_snapshot_name(ROOT,version)
    if snapshot_name:names.append(snapshot_name)
    for name in dict.fromkeys(names):
        path=ROOT/name
        if not path.is_file():raise FileNotFoundError(f'Обязательный файл поставки отсутствует: {name}')
        entries.append((path,prefix+'/'+name))
    with zipfile.ZipFile(io.BytesIO(data.getvalue())) as contents:
        stored=[(item.filename,contents.read(item.filename)) for item in contents.infolist() if not item.is_dir()]
    handle,temporary=tempfile.mkstemp(dir=str(destination.parent),prefix=destination.stem+'.tmp-',suffix='.zip')
    try:
        os.close(handle)
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as output:
            for path,arcname in entries:output.write(path,arcname)
            for filename,payload in stored:output.writestr(prefix+'/'+filename,payload)
        os.replace(temporary,destination)
    except BaseException:
        try:os.unlink(temporary)
        except OSError:pass
        raise
    print(str(destination),destination.stat().st_size,'bytes')
    return destination

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default=str(ROOT.parent/'MATERZERO_Studio_GDD_0.8.0.zip'))
    args=parser.parse_args();package(args.output)
