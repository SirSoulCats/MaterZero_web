"""Offline reference checks; withdrawn discussion must not be published."""
import shutil
from pathlib import Path
from studio.app import create_app
from scripts.raid_reference_model import run_checks
from scripts.migrate import migrate

ROOT = Path(__file__).resolve().parents[1]
WITHDRAWN = ('raid-spec-01', 'raid-qa-01')


def test_reference_model():
    report = run_checks()
    assert report['status'] == 'passed'
    assert report['check_groups'] == 13
    assert report['enumerated_cases'] == 1551


def test_withdrawn_discussion_absent_from_site_search_and_export(tmp_path):
    root = tmp_path / 'workspace'
    shutil.copytree(ROOT / 'originals', root / 'originals')
    shutil.copytree(ROOT / 'docs', root / 'docs')
    migrate(root)
    # Inspect delivered content, not merely the fresh migration fixture.
    for id in WITHDRAWN:
        assert not (ROOT / 'content' / f'{id}.md').exists()
    from studio.storage import connect
    # [hotfix] Живая БД в Git не входит: в чистом клоне проверяем доставленный
    # контент выше и временную миграцию ниже, а не падаем на отсутствующем файле.
    with connect(root) as db:
        assert db.execute("SELECT count(*) FROM documents WHERE id IN (?,?)",WITHDRAWN).fetchone()[0] == 0
    live_db = ROOT / 'data' / 'studio.sqlite'
    if live_db.is_file():
        with connect(ROOT) as db:
            assert db.execute("SELECT count(*) FROM documents WHERE id IN (?,?)",WITHDRAWN).fetchone()[0] == 0
    c = create_app(root, testing=True).test_client()
    for id in WITHDRAWN:
        assert c.get(f'/documents/{id}').status_code == 404
        assert c.get(f'/documents/{id}?edit=1').status_code == 404
        for path in ['/documents', '/search?q=25.6', '/print', '/export/markdown']:
            text=c.get(path).get_data(as_text=True)
            assert f'/documents/{id}' not in text
            assert f'<!-- {id} |' not in text
    assert 'Граничные случаи рейда — матрица A-01' not in c.get('/export/markdown').text
