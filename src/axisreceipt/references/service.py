from axisreceipt.references.binding import bind, changes, chronicles, counts, reportable


class Bench:
    def __init__(self, schedule, roster, readings):
        visible = reportable(schedule, readings)
        self._history = chronicles(visible)
        self._evidence = tuple(bind(schedule, roster, visible))
        self._item_index = {record.row.item: record for record in self._evidence}

    def get(self, item):
        return self._item_index.get(item)

    def report(self):
        return {
            **counts(self._evidence),
            "changes": changes(self._history),
            "rows": {
                key: {**record.document(), "revisions": self._history[key]}
                for key, record in self._item_index.items()
            },
            "orphans": [
                row.row.item
                for row in self._evidence
                if row.disposition == "unknown_prediction"
            ],
        }
