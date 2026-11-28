"""Independent ComplexGraph dataset loading and reproducible sampling."""
import json
import math
import os
import random
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_complexgraph_data(dataset):
    if dataset not in {'small', 'large', 'composite'}:
        raise ValueError('dataset must be small, large, or composite')
    candidates = []
    if os.environ.get('COMPLEXGRAPH_BASE_PATH'):
        candidates.append(Path(os.environ['COMPLEXGRAPH_BASE_PATH']))
    candidates.extend([PROJECT_ROOT / 'data/ComplexGraph', PROJECT_ROOT / 'data/faliwang/ComplexGraph',
                       PROJECT_ROOT / 'data/chenglin/ComplexGraph', Path('/data/faliwang/ComplexGraph')])
    for base in candidates:
        directory = base / dataset
        questions, graphs = directory / 'questions.json', directory / 'graphs.json'
        if questions.is_file() and graphs.is_file():
            with questions.open(encoding='utf-8') as f:
                question_data = json.load(f)
            with graphs.open(encoding='utf-8') as f:
                graph_data = json.load(f)
            if not question_data or not graph_data:
                raise ValueError(f'Empty dataset: {directory}')
            return question_data, graph_data
    raise FileNotFoundError(f'ComplexGraph {dataset} not found; set COMPLEXGRAPH_BASE_PATH')


def sample_instances(instances, percentage, seed, group_index, max_instances):
    if percentage < 100:
        count = math.ceil(len(instances) * percentage / 100)
        selected = random.Random(seed + group_index).sample(instances, count)
    else:
        selected = list(instances)
    return selected[:max_instances] if max_instances is not None else selected
