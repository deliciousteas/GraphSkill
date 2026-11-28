"""Plot evaluation metrics from a run_topk_sensitivity output directory."""

import argparse
import json
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results_dir", type=Path, default=Path.cwd() / "test_top_K")
    args = parser.parse_args()
    results_dir = args.results_dir.expanduser().resolve()

    summaries = []
    for metrics_file in results_dir.glob("top_k_*/evaluation_metrics.json"):
        with metrics_file.open("r", encoding="utf-8") as file:
            metrics = json.load(file)
        summaries.append(metrics)
    summaries.sort(key=lambda item: item.get("top_k", 0))
    if not summaries:
        parser.error(f"No top_k evaluation_metrics.json files found under {results_dir}")

    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit("Plotting requires matplotlib. Install it with: pip install matplotlib") from exc

    top_ks = [item["top_k"] for item in summaries]
    accuracy = [item["overall_metrics"]["overall_accuracy"] for item in summaries]
    panels = [("Answer accuracy", "Accuracy (%)", [("Accuracy", accuracy)])]

    performance = [item.get("performance_metrics", {}) for item in summaries]
    optional_performance_panels = [
        ("total_retrieval_time_seconds", "Retrieval time", "Total seconds"),
        ("total_code_generation_time_seconds", "Code generation time", "Total seconds"),
        ("total_time_seconds", "Total retrieval + generation time", "Total seconds"),
    ]
    for metric, title, ylabel in optional_performance_panels:
        if all(metric in item for item in performance):
            panels.append((title, ylabel, [(title, [item[metric] for item in performance])]))

    token_metrics = ("estimated_input_tokens", "estimated_output_tokens")
    if all(all(metric in item for metric in token_metrics) for item in performance):
        panels.append((
            "Estimated retrieval tokens",
            "Tokens",
            [
                ("Input", [item["estimated_input_tokens"] for item in performance]),
                ("Output", [item["estimated_output_tokens"] for item in performance]),
            ],
        ))

    quality = [item.get("retrieval_quality", {}) for item in summaries]
    quality_metrics = (
        ("macro_precision", "Precision"),
        ("macro_recall", "Recall"),
        ("macro_f1", "F1"),
    )
    if all(all(metric in item for metric, _ in quality_metrics) for item in quality):
        panels.append((
            "Retrieval quality (macro average)",
            "Score",
            [(label, [item[metric] for item in quality]) for metric, label in quality_metrics],
        ))

    columns = 3
    rows = math.ceil(len(panels) / columns)
    fig, axes = plt.subplots(rows, columns, figsize=(6 * columns, 4.5 * rows), squeeze=False)
    flat_axes = list(axes.flat)
    for axis, (title, ylabel, series) in zip(flat_axes, panels):
        for label, values in series:
            axis.plot(top_ks, values, marker="o", label=label)
        axis.set_title(title)
        axis.set_xlabel("top_k")
        axis.set_ylabel(ylabel)
        axis.set_xticks(top_ks)
        axis.grid(True, alpha=0.3)
        if len(series) > 1:
            axis.legend()
        if title.startswith("Retrieval quality"):
            axis.set_ylim(0, 1)
    for axis in flat_axes[len(panels):]:
        fig.delaxes(axis)

    fig.suptitle("Effect of top_k on evaluation metrics")
    fig.tight_layout()
    output_path = results_dir / "topk_sensitivity_metrics.png"
    fig.savefig(output_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    summary_path = results_dir / "topk_sensitivity_summary.json"
    summary_path.write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved chart: {output_path}")
    print(f"Saved metric summary: {summary_path}")


if __name__ == "__main__":
    main()
