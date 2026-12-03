"""Local-first entrypoint. No cloud, Node.js, or game engine required."""
import argparse
import os
from pathlib import Path
from filelock import FileLock
from scripts.migrate import migrate
from studio.app import create_app
from waitress import serve
from studio.storage import connect

def main():
    p=argparse.ArgumentParser(description='MATERZERO Studio — локальная GDD-среда')
    p.add_argument('--host',default='127.0.0.1',help='По умолчанию доступ только с этого ПК')
    p.add_argument('--port',default=8000,type=int)
    args=p.parse_args()
    root=Path(os.environ.get('MZ_WORKSPACE',Path(__file__).resolve().parent)).resolve()
    (root/'data').mkdir(exist_ok=True)
    with FileLock(str(root/'data/migration.lock')):migrate(root)
    app=create_app(root)
    with connect(root) as c:version=c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()[0]
    print(f'MATERZERO Studio: http://{args.host}:{args.port} | GDD {version} | Ctrl+C — остановить',flush=True)
    if args.host not in ('127.0.0.1','localhost'):print('ВНИМАНИЕ: сетевой режим без авторизации. Только доверенная среда; не публикуйте в интернете.',flush=True)
    serve(app,host=args.host,port=args.port,threads=4,max_request_body_size=19*1024*1024)
if __name__=='__main__':main()
