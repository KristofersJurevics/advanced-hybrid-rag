import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest


@pytest.mark.parametrize(
    ("report_type", "hit_metric", "hit_heading"),
    [
        ({"suite": "public"}, "rank1_hit_rate", "Rank-1 Hit Rate"),
        ({"document": "sample.pdf"}, "page_hit_rate", "Page Hit Rate@3"),
    ],
)
def test_plot_benchmarks_writes_valid_svg(tmp_path, report_type, hit_metric, hit_heading):
    report_file = tmp_path / "evaluation_report.json"
    svg_file = tmp_path / "comparison.svg"
    report_file.write_text(
        json.dumps(
            {
                **report_type,
                "top_k": 3,
                "results": [
                    {
                        "strategy": "Dense < Hybrid & BM25",
                        "evidence_recall": 0.8,
                        hit_metric: 0.5,
                        "mrr": 0.625,
                        "avg_latency_ms": 0,
                    },
                    {
                        "strategy": "Dense Only",
                        "evidence_recall": 0.6,
                        hit_metric: 0.4,
                        "mrr": 0.5,
                        "avg_latency_ms": 0,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    script = Path(__file__).resolve().parents[1] / "scripts" / "plot_benchmarks.py"

    subprocess.run(
        [sys.executable, str(script), "--input", str(report_file), "--output", str(svg_file)],
        check=True,
    )

    root = ET.parse(svg_file).getroot()
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    labels = [node.text for node in root.findall(".//{*}text")]
    assert {"Evidence Recall@3", hit_heading, "MRR@3", "Average Latency (ms)"}.issubset(labels)
    assert labels.count("Dense < Hybrid & BM25") == 4
    assert labels.count("Dense Only") == 4
    assert "0.6250" in labels
    recall_panel = root.find("{*}g")
    assert recall_panel is not None
    bars = [node for node in recall_panel.findall("{*}rect") if node.attrib.get("fill") == "#285f9e"]
    assert float(bars[0].attrib["width"]) > float(bars[1].attrib["width"]) > 0
