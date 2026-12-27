"""In-memory record store with JSON persistence."""

import copy
import json

from .errors import Conflict, NotFound


class Store:
    def __init__(self):
        self._data = {}
        self._sequence = {}

    def insert(self, collection, record, record_id=None):
        records = self._data.setdefault(collection, {})
        if record_id is None:
            number = self._sequence.get(collection, 0) + 1
            self._sequence[collection] = number
            record_id = f"{collection}-{number}"
        if record_id in records:
            raise Conflict(f"{collection} {record_id} already exists")
        records[record_id] = {**copy.deepcopy(record), "id": record_id}
        return copy.deepcopy(records[record_id])

    def get(self, collection, record_id):
        try:
            return copy.deepcopy(self._data[collection][record_id])
        except KeyError:
            raise NotFound(f"{collection} {record_id} not found") from None

    def exists(self, collection, record_id):
        return record_id in self._data.get(collection, {})

    def update(self, collection, record_id, **changes):
        self.get(collection, record_id)
        self._data[collection][record_id].update(copy.deepcopy(changes))
        return self.get(collection, record_id)

    def find(self, collection, **criteria):
        return [
            copy.deepcopy(record)
            for record in self._data.get(collection, {}).values()
            if all(record.get(key) == value for key, value in criteria.items())
        ]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"data": self._data, "sequence": self._sequence}, handle)

    def load(self, path):
        with open(path, encoding="utf-8") as handle:
            content = json.load(handle)
        self._data = content["data"]
        self._sequence = content["sequence"]
