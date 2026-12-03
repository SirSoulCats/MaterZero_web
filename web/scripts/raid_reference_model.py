"""A-01 proposed rules, NOT game code or network/persistence validation.

Run: python scripts/raid_reference_model.py
Uses deterministic enumeration, no random 'player' simulation. Standard library only.
"""
from dataclasses import asdict, dataclass
from itertools import permutations, product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def contract_success(objective, proof_required, proof_present, extracted_alive):
    return objective and (not proof_required or proof_present) and extracted_alive > 0


def reanchor_remaining(data):
    if data < 0:
        raise ValueError('Negative DATA')
    return data // 2


def chip_ceiling(data):
    if data < 0:
        raise ValueError('Negative DATA')
    return 3 * data // 4


def split_fund(fund, players):
    if fund < 0 or not players or len(set(players)) != len(players):
        raise ValueError('Invalid fund/participants')
    # Stable ID order receives any indivisible remainder; a proposal, not canon.
    ids = sorted(players)
    q, r = divmod(fund, len(ids))
    return {p: q + (i < r) for i, p in enumerate(ids)}


@dataclass(frozen=True)
class Result:
    raid: str
    contract: str
    objective: bool
    proof_required: bool
    proof_present: bool
    extracted_alive: int
    fund: int
    players: tuple


class Ledger:
    """Serial in-memory settlement oracle. No crash safety or distributed atomicity."""
    def __init__(self):
        self.terminal = {}
        self.results = {}
        self.paid_contracts = set()
        self.wallet = {}

    def settle(self, result):
        if result.raid in self.terminal:
            if self.terminal[result.raid] == 'settled' and self.results[result.raid] == result:
                return False
            raise ValueError('Terminal state or conflicting replay')
        if result.extracted_alive < 0 or result.extracted_alive > len(result.players):
            raise ValueError('Invalid extracted count')
        shares = split_fund(result.fund, result.players)
        success = contract_success(result.objective, result.proof_required,
                                   result.proof_present, result.extracted_alive)
        if success and result.contract in self.paid_contracts:
            raise ValueError('Contract already paid')
        # Validate first. Atomic ONLY in this serial, no-I/O reference model.
        if success:
            for player, amount in shares.items():
                self.wallet[player] = self.wallet.get(player, 0) + amount
            self.paid_contracts.add(result.contract)
        self.results[result.raid] = result
        self.terminal[result.raid] = 'settled'
        return True

    def abort(self, raid):
        if raid in self.terminal:
            return False
        self.terminal[raid] = 'aborted'
        return True


class Ownership:
    """One item / one container in serialized moves, NOT a concurrent protocol."""
    def __init__(self):
        self.where = {'item-X': 'host'}

    def move(self, item, expected, destination):
        if self.where.get(item) != expected:
            return False
        self.where[item] = destination
        return True


def run_checks():
    checks = []

    def record(name, cases):
        checks.append({'name': name, 'cases': cases, 'status': 'passed'})

    n = 0
    for objective, required, present, count in product([False, True], [False, True], [False, True], [0, 1, 2]):
        got = contract_success(objective, required, present, count)
        expected = bool(objective and count > 0 and (present or not required))
        assert got == expected
        n += 1
    record('contract_truth_table', n)

    for data in range(201):
        remaining = reanchor_remaining(data)
        recovered = chip_ceiling(remaining)
        assert 0 <= recovered <= remaining <= data
        assert remaining * 2 <= data < (remaining + 1) * 2
        assert recovered * 4 <= remaining * 3 < (recovered + 1) * 4
    assert chip_ceiling(reanchor_remaining(100)) == 37
    record('data_rounding_and_no_multiplication_0_to_200', 201)

    for fund, count in product(range(601), [1, 2]):
        shares = split_fund(fund, tuple(f'p{i}' for i in range(count)))
        assert sum(shares.values()) == fund
        assert max(shares.values()) - min(shares.values()) <= 1
    record('contract_fund_conservation_0_to_600', 1202)

    result = Result('raid-1', 'contract-1', True, True, True, 1, 100, ('host', 'guest'))
    ledger = Ledger()
    assert ledger.settle(result)
    for _ in range(100):
        assert ledger.settle(result) is False
    assert ledger.wallet == {'guest': 50, 'host': 50}
    record('duplicate_result_delivery', 100)

    bad = Result('raid-1', 'contract-1', True, True, True, 2, 600, ('host', 'guest'))
    before = (dict(ledger.wallet), dict(ledger.terminal), set(ledger.paid_contracts))
    try:
        ledger.settle(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('Conflicting result accepted')
    assert before == (ledger.wallet, ledger.terminal, ledger.paid_contracts)
    record('conflicting_replay_has_no_side_effect', 1)

    other = Result('raid-2', 'contract-1', True, True, True, 1, 100, ('host', 'guest'))
    try:
        ledger.settle(other)
    except ValueError:
        pass
    else:
        raise AssertionError('Contract double paid')
    assert 'raid-2' not in ledger.terminal and sum(ledger.wallet.values()) == 100
    record('same_contract_in_another_raid_rejected', 1)

    assert ledger.abort('raid-1') is False
    assert ledger.terminal['raid-1'] == 'settled'
    record('settled_cannot_be_aborted', 1)

    aborted = Ledger()
    assert aborted.abort('raid-1')
    try:
        aborted.settle(result)
    except ValueError:
        pass
    else:
        raise AssertionError('Aborted raid paid')
    assert not aborted.wallet
    record('aborted_cannot_be_settled', 1)

    for objective, required, present, count in [(True, True, False, 1), (True, False, False, 0), (False, False, False, 1)]:
        failed = Ledger()
        failed.settle(Result('r', 'c', objective, required, present, count, 100, ('h',)))
        assert not failed.wallet
    record('missing_proof_wipe_and_unfinished_goal_pay_zero', 3)

    for order in permutations(('host', 'guest')):
        ownership = Ownership()
        assert ownership.move('item-X', 'host', 'floor')
        first = ownership.move('item-X', 'floor', order[0])
        second = ownership.move('item-X', 'floor', order[1])
        assert first and not second and ownership.where['item-X'] == order[0]
    record('two_serialized_pickup_orders', 2)

    for order in permutations(('deliver', 'abort', 'replay')):
        mixed = Ledger()
        for action in order:
            try:
                mixed.abort('raid-1') if action == 'abort' else mixed.settle(result)
            except ValueError:
                assert mixed.terminal['raid-1'] == 'aborted'
        assert sum(mixed.wallet.values()) in (0, 100)
        assert len(mixed.terminal) == 1
    record('terminal_event_order_permutations', 6)

    expected_times = [(1.0, 100.0, 70.0), (1.4, 100/1.4, 70/1.4),
                      (1.8, 100/1.8, 70/1.8), (2.2, 100/2.2, 70/2.2), (2.5, 40.0, 28.0)]
    for rate, first, following in expected_times:
        assert abs(rate * first - 100) < 1e-9
        assert abs(rate * following + 30 - 100) < 1e-9
    assert abs((100 - (5*2 + 2*8 + 10)) / 2.5 - 25.6) < 1e-9
    record('cascade_constant_rate_arithmetic', 6)

    economics = []
    for loss in (130, 330, 550):
        p = loss / (140 + loss)
        assert abs(p*140 - (1-p)*loss) < 1e-9
        economics.append({'loss_assumption': loss, 'break_even_success_rate': p,
                          'expected_net_at_60_percent_success': round(.6*140 - .4*loss, 2)})
    record('economy_sensitivity_break_even', 3)

    return {
        'iteration': 'A-01', 'gdd_version': '2.5', 'status': 'passed',
        'scope': 'Proposed D01-D04=A. Serial in-memory reference model and arithmetic, NOT the game.',
        'check_groups': len(checks), 'enumerated_cases': sum(c['cases'] for c in checks),
        'checks': checks, 'economics_assumptions_not_balance': economics,
        'excluded': ['real networking', 'crash recovery', 'durable journal', 'host rollback item restitution',
                     'actual item concurrency', 'chip invalidation protocol', 'navmesh/topology',
                     'player behavior', 'playtest', 'Core Web Vitals'],
        'example_payload': asdict(result),
    }


if __name__ == '__main__':
    report = run_checks()
    target = ROOT / 'docs/RAID_MODEL_REPORT.json'
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('status', 'check_groups', 'enumerated_cases')}, ensure_ascii=False))
    print(target)
