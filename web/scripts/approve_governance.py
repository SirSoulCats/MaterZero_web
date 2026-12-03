"""Apply the explicit author approval V-A / J-A / E-B to this workspace.

Not run automatically on opening an unrelated or restored workspace. This is a
one-time, idempotent release operation, not a general approval engine.
"""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from filelock import FileLock
from studio.storage import connect, event, init, now

KEY = 'approval_va_ja_eb_applied'
APPROVAL = 'Автор явно одобрил V-A, J-A и E-B в текущей беседе. Это смысл решения, не дословная цитата; URL сообщения не предоставлен.'
SCOPE = ('V-A и J-A одобрены к реализации. E-B выбран для дальнейшего технического обсуждения; '
         'согласно формулировке предложения это НЕ разрешение писать весь редактор. '
         'D01–D04, новые арты и изменения игровых правил не утверждены. '
         'Постоянная ссылка на сообщение чата не предоставлена.')


def apply(root, session_date='2026-12-01'):
    root = Path(root)
    init(root)
    with FileLock(str(root/'data/write.lock')), connect(root) as c:
        previous = c.execute('SELECT value FROM meta WHERE key=?', (KEY,)).fetchone()
        if previous:
            return int(previous[0])
        old = c.execute("SELECT value FROM meta WHERE key='gdd_version'").fetchone()[0]
        if old not in ('2.5', '0.1.0'):
            raise ValueError('Неожиданная версия: операция остановлена, нужно новое согласование.')
        c.execute("UPDATE meta SET value='0.1.0' WHERE key='gdd_version'")
        c.execute("INSERT OR IGNORE INTO meta VALUES ('legacy_source_version','2.5')")
        approval = event(c, 'Приняты V-A, J-A и направление E-B', SCOPE,
            version='0.1.0', occurred_on=session_date, category='Дизайн-решение', scope='Версионирование и управление проектом',
            reason='Явное одобрение автора после обсуждения. Новая точка отсчёта соответствует пре-продакшну; 0.1.0 не означает 10% готовности.',
            initiator='Автор', discussion_ref=APPROVAL, target_url='/audit#version-history', needs_context=False,record_kind='curated')
        c.execute('''INSERT INTO gdd_versions(version,released_on,recorded_at,previous_version,status,reason,approval_entry_id)
                     VALUES (?,?,?,?,?,?,?)''', ('0.1.0',session_date,now(),'legacy '+old,'Пре-продакшн / рабочая редакция',
                     'Переход на Semantic GDD Versioning по решению V-A. Исходная 2.5 и недатированная история прежних редакций сохранены; игровые системы не переутверждены.',approval))
        common = dict(version='0.1.0',occurred_on=session_date,initiator='Агент по одобрению автора',
                      discussion_ref=APPROVAL,discussion_url=f'/changelog/entries/{approval}',needs_context=False,record_kind='curated')
        event(c,'Структурированный Changelog и единый аудит',
            'Добавлены записи с категорией, датой события, временем регистрации, областью, причиной, инициатором и основанием; публичные фильтры по категориям, датам, версиям и тексту; постоянные ссылки и уточнения без перезаписи истории. Новые штатные операции записываются автоматически, пропущенные основания отмечаются.',
            category='Добавлено',scope='Сайт / журнал изменений',reason='Реализация одобренного J-A; уменьшение расхождений между публичной историей и фактическими операциями.',target_url='/changelog',**common)
        event(c,'Обновлены версия, экспорт и совместимость backup',
            'Текущий GDD 0.1.0 отображается в интерфейсе, печати и именах актуальных экспортов. Schema 1 дополнена таблицами журнала до Schema 2. Восстановление принимает backup схем 1 и 2; старые источники и их номера не переписаны. Studio остаётся 0.1.0 как отдельная техническая метка.',
            category='Изменено',scope='Хранилище / версия / экспорт',reason='Согласованное применение V-A и необходимые для J-A данные журнала, миграция и восстановление.',target_url='/audit#version-history',**common)
        c.execute('INSERT INTO meta VALUES (?,?)', (KEY,str(approval)))
        return approval


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--session-date',default='2026-12-01')
    args=p.parse_args()
    print('Approval entry:',apply(args.workspace,args.session_date))
