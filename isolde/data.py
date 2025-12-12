class Transaction:
    def __init__(self, reads, writes):
        self.object_set = None
        self.reads = dict(reads)
        self.writes = dict(writes)

    def __str__(self) -> str:
        reads = " ".join([f"r({k}, {v})" for (k, v) in self.reads.items()])
        writes = " ".join([f"w({k}, {v})" for (k, v) in self.writes.items()])
        return reads + " " + writes

    def objects(self):
        if self.object_set == None:
            self.object_set = {
                o for o in list(self.reads.keys()) + list(self.writes.keys())
            }
        return self.object_set


class History:
    def __init__(self, transactions):
        self.transactions = transactions

    def txn_ids(self):
        return range(len(self.transactions))

    def txn_num(self):
        return len(self.transactions)

    def objects(self):
        return {o for txn in self.transactions for o in txn.objects()}

    def __str__(self) -> str:
        return "\n".join(
            [f"t{idx} : {t.__str__()}" for idx, t in enumerate(self.transactions)]
        )


causality_violation = History(
    [
        Transaction([(0, 0)], [(0, 1)]),
        Transaction([(0, 1), (1, 0)], [(1, 1)]),
        Transaction([(0, 0), (1, 1)], []),
    ]
)

lost_update = History(
    [Transaction([(0, 0)], [(0, 1)]), Transaction([(0, 0)], [(0, 1)])]
)

long_fork = History(
    [
        Transaction([(0, 0)], [(0, 1)]),
        Transaction([(1, 0)], [(1, 1)]),
        Transaction([(0, 0), (1, 1)], []),
        Transaction([(0, 1), (1, 0)], []),
    ]
)


write_skew = History(
    [
        Transaction([], [(0, 10), (1, 10)]),
        Transaction([(0, 10), (1, 10)], [(0, -5)]),
        Transaction([(0, 10), (1, 10)], [(1, -5)]),
    ]
)

example_histories = [
    ("Causality Violation", causality_violation),
    ("Lost Update", lost_update),
    ("Long Fork", long_fork),
    ("Write Skew", write_skew),
]
