"""Render a retrieval evaluation report as an SVG without plotting dependencies."""

import argparse
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET


def _text(parent, x, y, value, **attributes):
    ET.SubElement(parent, "text", x=str(x), y=str(y), attrib=attributes).text = value


def render_report(report):
    results = report["results"]
    if not results:
        raise ValueError("the report contains no retrieval results")

    top_k = report["top_k"]
    names = [result["strategy"] for result in results]
    metrics = [
        ("evidence_recall", f"Evidence Recall@{top_k}", ".1%"),
        ("rank1_hit_rate", "Rank-1 Hit Rate", ".1%")
        if report.get("suite") == "public"
        else ("page_hit_rate", f"Page Hit Rate@{top_k}", ".1%"),
        ("mrr", f"MRR@{top_k}", ".4f"),
        ("avg_latency_ms", "Average Latency (ms)", ".2f"),
    ]

    bar_start = max(215, max(len(name) for name in names) * 9 + 35)
    bar_span = 280
    panel_height = 56 + 26 * len(results)
    width = bar_start + bar_span + 110
    height = 64 + len(metrics) * panel_height
    svg = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        viewBox=f"0 0 {width} {height}",
        width=str(width),
        height=str(height),
        role="img",
        attrib={"aria-labelledby": "title", "font-family": "system-ui, sans-serif", "fill": "#17283c"},
    )
    ET.SubElement(svg, "title", id="title").text = "Retrieval benchmark comparison"
    ET.SubElement(svg, "rect", width="100%", height="100%", fill="#f3f6fa")
    _text(svg, 24, 39, "Retrieval benchmark comparison", **{"font-size": "22", "font-weight": "700"})

    for index, (key, heading, value_format) in enumerate(metrics):
        values = [float(result[key]) for result in results]
        is_latency = key == "avg_latency_ms"
        if any(not math.isfinite(value) or value < 0 or (not is_latency and value > 1) for value in values):
            raise ValueError(f"invalid values for {key}")
        scale = (max(values) or 1) if is_latency else 1
        top = 56 + index * panel_height
        group = ET.SubElement(svg, "g", transform=f"translate(0 {top})")
        ET.SubElement(group, "rect", x="14", width=str(width - 28), height=str(panel_height - 10), rx="7", fill="#fff")
        _text(group, 28, 27, heading, **{"font-size": "16", "font-weight": "650"})
        for row, (name, value) in enumerate(zip(names, values, strict=True)):
            y = 40 + row * 26
            _text(group, 28, y + 13, name, **{"font-size": "13"})
            ET.SubElement(group, "rect", x=str(bar_start), y=str(y), width=str(bar_span), height="15", fill="#e5edf6")
            ET.SubElement(
                group,
                "rect",
                x=str(bar_start),
                y=str(y),
                width=f"{value / scale * bar_span:.2f}",
                height="15",
                fill="#0f766e" if is_latency else "#285f9e",
            )
            _text(group, bar_start + bar_span + 12, y + 13, format(value, value_format), **{"font-size": "13"})
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, required=True, help="Evaluation report JSON from --suite public or --compare"
    )
    parser.add_argument("--output", type=Path, default=Path("benchmark_comparison.svg"), help="Path to write the SVG")
    args = parser.parse_args()
    try:
        report = json.loads(args.input.read_text(encoding="utf-8"))
        ET.ElementTree(render_report(report)).write(args.output, encoding="utf-8", xml_declaration=True)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
