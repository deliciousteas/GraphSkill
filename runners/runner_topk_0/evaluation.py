"""Metrics are computed from saved per-instance predictions."""


def evaluate_results(results):
    tasks = {}
    total = correct = errors = 0
    for result in results:
        predictions = result['predictions']
        n = len(predictions)
        hits = sum(bool(p.get('is_correct')) for p in predictions)
        failures = sum(bool(p.get('error')) for p in predictions)
        total += n
        correct += hits
        errors += failures
        key = f"{result['task_name']}_weighted_{result['weighted']}_directed_{result['directed']}"
        tasks[key] = {'total_instances': n, 'correct_count': hits,
                      'correct_rate': hits / n if n else 0.0, 'error_count': failures}
    return {'top_k': 0, 'retrieval_method': 'none', 'task_metrics': tasks,
            'overall_metrics': {'total_tasks': len(results), 'total_instances': total,
                                'total_correct': correct, 'error_count': errors,
                                'overall_accuracy': correct / total * 100 if total else 0.0},
            'per_task_accuracy': {k: v['correct_rate'] for k, v in tasks.items()},
            'performance_metrics': {
                'total_code_generation_time_seconds': sum(r['code_generation_time'] for r in results),
                'total_execution_time_seconds': sum(r['execution_time'] for r in results),
                'generation_input_tokens': sum(r['generation_input_tokens'] or 0 for r in results) if all(r['generation_input_tokens'] is not None for r in results) else None,
                'generation_output_tokens': sum(r['generation_output_tokens'] or 0 for r in results) if all(r['generation_output_tokens'] is not None for r in results) else None}}
