"""Restore an application backup into a NEW project folder; never overwrite work.

Принимает два формата: storage-backup (`/export/backup`, только данные) и
package-ZIP от `scripts/package.py` (код + данные с префиксом `MaterZero_Studio/`).
В package-режиме префикс срезается, кодовые записи пропускаются: код назначения
берётся из текущего дерева CODE_ROOT, данные — из архива. Проверки путей,
целостности БД и манифеста одинаковы для обоих форматов.
"""
import argparse
import json
import shutil
import sqlite3
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

CODE_ROOT=Path(__file__).resolve().parents[1]

def restore(archive,destination):
    destination=Path(destination).resolve()
    if destination==CODE_ROOT or CODE_ROOT in destination.parents:raise ValueError('Восстанавливайте в новую соседнюю папку, а не внутрь текущего проекта.')
    if destination.exists():raise ValueError('Папка назначения уже существует. Укажите новую папку: существующие файлы не перезаписываются.')
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as temp:
        infos=z.infolist()
        if len(infos)>25000 or sum(i.file_size for i in infos)>2*1024**3:raise ValueError('Архив превышает безопасный лимит восстановления (2 ГБ / 25000 файлов).')
        prefix='MaterZero_Studio/'
        package_mode=bool(infos) and all(i.filename.startswith(prefix) for i in infos if i.filename)
        code_dirs={'studio','templates','static','scripts','tests'}
        code_files={'run.py','README.md','requirements.txt','requirements-dev.txt','start_windows.bat','start_macos_linux.sh','.gitignore'}
        def is_code_entry(p):
            if not p.parts:return False
            if p.parts[0] in code_dirs:return True
            return len(p.parts)==1 and (p.parts[0] in code_files or __import__('re').fullmatch(r'MaterZero_GDD_v.+\.md',p.parts[0]) is not None)
        names=set()
        for info in infos:
            name=info.filename[len(prefix):] if package_mode else info.filename
            if not name:continue
            p=PurePosixPath(name)
            if '\\' in name or p.is_absolute() or '..' in p.parts or stat.S_ISLNK(info.external_attr>>16):raise ValueError('Опасный путь в архиве.')
            if name in names:raise ValueError('Дублирующийся путь в архиве.')
            names.add(name)
            if package_mode and is_code_entry(p):continue
            if name!='BACKUP.json' and name!='data/studio.sqlite' and name!='CHANGELOG.md' and (not p.parts or p.parts[0] not in ['content','originals','media','docs']):raise ValueError('Неожиданный файл в архиве: '+name)
            if info.is_dir():continue
            target=Path(temp).joinpath(*p.parts);target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src, target.open('wb') as dest:shutil.copyfileobj(src,dest)
        manifest=json.loads((Path(temp)/'BACKUP.json').read_text())
        if manifest.get('schema') not in (1,2):raise ValueError('Несовместимая схема резервной копии.')
        db=Path(temp)/'data/studio.sqlite'
        with sqlite3.connect(db) as c:
            if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or c.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Ошибка целостности базы данных.')
            for path, in c.execute('SELECT path FROM documents'):
                p=PurePosixPath(path)
                if p.is_absolute() or '..' in p.parts or not p.parts or p.parts[0]!='content' or not Path(temp).joinpath(*p.parts).is_file():raise ValueError('Документ отсутствует или содержит опасный путь.')
            for filename,sha in c.execute('SELECT filename,sha FROM assets'):
                if not __import__('re').fullmatch('[a-f0-9]{64}',sha) or filename!=sha+'.webp':raise ValueError('Некорректное имя медиафайла.')
                for suffix in ['.webp','.thumb.webp','.original']:
                    if not (Path(temp)/'media'/f'{sha}{suffix}').is_file():raise ValueError('Отсутствует медиафайл.')
        if manifest.get('schema')==2:
            with sqlite3.connect(db) as c:
                if c.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0]!='2':raise ValueError('Схема манифеста не совпадает с базой.')
                for table in ['change_entries','gdd_versions']:
                    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone():raise ValueError('Отсутствует таблица журнала.')
        shutil.copytree(CODE_ROOT,destination,ignore=shutil.ignore_patterns('.venv','__pycache__','.pytest_cache','node_modules','data','media','content','originals','docs','exports','*.zip','screenshots'))
        for folder in ['data','media','content','originals','docs']:
            src=Path(temp)/folder
            if src.exists():shutil.copytree(src,destination/folder,dirs_exist_ok=True)
        (destination/'data').mkdir(exist_ok=True)
    return destination

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--to',required=True,type=Path)
    args=p.parse_args()
    try:dest=restore(args.archive,args.to)
    except (ValueError,OSError,zipfile.BadZipFile) as e:p.exit(1,str(e)+'\n')
    print(f'Восстановлено: {dest}\nЗапуск: cd "{dest}" и python run.py')
if __name__=='__main__':main()
