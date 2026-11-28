"""JSON output helpers."""
import json


def save_json(path, data):
    def convert(value):
        if isinstance(value, set):
            return sorted(value, key=str)
        raise TypeError(f'Cannot serialize {type(value).__name__}')
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=convert), encoding='utf-8')
