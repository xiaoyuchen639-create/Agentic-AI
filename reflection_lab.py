"""Run the chart reflection lab with local Ollama models."""
import argparse
import ast
import base64
import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from urllib.request import Request, urlopen


def summarize_sales(path):
    """Aggregate recorded Q1 transactions using exact decimal arithmetic."""
    records = {2024: [], 2025: []}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            day = date.fromisoformat(row["date"])
            if day.year in records and day.month <= 3:
                records[day.year].append((day, Decimal(row["price"])))

    summary = {}
    for year, entries in records.items():
        if not entries:
            raise ValueError(f"No Q1 records for {year}")
        days, prices = zip(*entries)
        summary[str(year)] = {
            "total": str(sum(prices)), "count": len(entries),
            "first": min(days).isoformat(), "last": max(days).isoformat(),
        }
    return summary


def ask_model(model, prompt, image=None):
    """Send text and, for reflection, the first draft PNG to Ollama."""
    message = {"role": "user", "content": prompt}
    if image is not None:
        message["images"] = [base64.b64encode(image.read_bytes()).decode("ascii")]
    fields = {
        "kind": {"type": "string", "enum": ["bar", "barh"]},
        "title": {"type": "string"},
        "label": {"type": "string"},
        "color": {"type": "string", "enum": ["#00796B", "#1565C0", "#6A1B9A", "#455A64"]},
    }
    if image is not None:
        fields["feedback"] = {"type": "string"}
    schema = {"type": "object", "properties": fields, "required": list(fields),
              "additionalProperties": False}
    payload = {"format": schema, "model": model, "messages": [message], "stream": False,
               "options": {"temperature": 0, "seed": 42}}
    request = Request("http://127.0.0.1:11434/api/chat",
                      data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=600) as response:
        return json.load(response)["message"]["content"]


def chart_code_from_response(reply):
    """Convert model-selected chart arguments into the lab's tagged Python call."""
    result = json.loads(reply)
    args = ", ".join(repr(result[field]) for field in ("kind", "title", "label", "color"))
    return f"<execute_python>draw_chart({args})</execute_python>"


def parse_chart_code(reply):
    """Parse a single draw_chart call with four literal string arguments."""
    import re

    match = re.search(r"<execute_python>\s*(.*?)\s*</execute_python>", reply, re.S)
    if not match:
        raise ValueError("Model response did not include an execute_python block.")
    code = match[1].strip()
    call = ast.parse(code, mode="eval").body
    if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
            and call.func.id == "draw_chart" and len(call.args) == 4
            and not call.keywords):
        raise ValueError("Expected one draw_chart call with four positional arguments.")
    arguments = [ast.literal_eval(arg) for arg in call.args]
    if not all(isinstance(arg, str) and 0 < len(arg) <= 100 for arg in arguments):
        raise ValueError("Chart arguments must be strings of 1 to 100 characters.")
    return code, arguments


def render_chart(arguments, summary, path):
    """Execute the validated plotting call and save a headless PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kind, title, label, color = arguments
    years = list(summary)
    totals = [float(summary[year]["total"]) for year in years]
    labels = [
        f"{year}\n{summary[year]['first'][5:]} to {summary[year]['last'][5:]}"
        for year in years
    ]
    fig, ax = plt.subplots(figsize=(8, 5))
    try:
        if kind == "bar":
            bars = ax.bar(labels, totals, color=color, width=0.55)
            ax.set_ylim(0, max(totals) * 1.18)
            ax.set_ylabel(label)
            ax.yaxis.grid(alpha=0.25)
        elif kind == "barh":
            bars = ax.barh(labels, totals, color=color, height=0.55)
            ax.set_xlim(0, max(totals) * 1.18)
            ax.set_xlabel(label)
            ax.xaxis.grid(alpha=0.25)
        else:
            raise ValueError("Chart kind must be bar or barh.")
        ax.bar_label(bars, labels=[f"{total:,.2f}" for total in totals], padding=4)
        ax.set_axisbelow(True)
        ax.set_title(title, loc="left", wrap=True)
        fig.text(0.12, 0.02, "Recorded periods only. Neither year has complete Q1 data.")
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        fig.savefig(path, dpi=150)
    finally:
        plt.close(fig)


def run_workflow(dataset, output, generator, reviewer, prompt_style, review_note=""):
    """Generate and render V1, then review its image and code and render V2."""
    summary = summarize_sales(dataset)
    output.mkdir(parents=True, exist_ok=False)
    task = (
        f"Compare recorded Q1 coffee sales for 2024 and 2025. Facts: {json.dumps(summary)}. "
        "Data cover only part of both quarters. The renderer handles totals and dates. "
        "Choose the chart kind, title, axis label, and color as JSON fields. "
        "For kind, bar means vertical and barh means horizontal. "
        "Use Sales amount as the axis label when no currency is given."
    )
    if prompt_style == "guided":
        task += (
            " Use a concise title that says recorded sales, an axis label that explains "
            "the sales amount, and a color with clear contrast on white."
        )

    generation_prompt = task + " Return only the structured chart arguments."
    (output / "generation_prompt.txt").write_text(generation_prompt, encoding="utf-8")
    first = ask_model(generator, generation_prompt)
    (output / "v1_response.txt").write_text(first, encoding="utf-8")
    code_v1, arguments = parse_chart_code(chart_code_from_response(first))
    (output / "chart_v1.py").write_text(code_v1 + "\n", encoding="utf-8")
    chart_v1 = output / "chart_v1.png"
    render_chart(arguments, summary, chart_v1)

    review_prompt = (
        task + f"\nReview the attached chart and the actual V1 code:\n{code_v1}\n"
        "Give concrete feedback on accuracy, readability, labels, and color. "
        "Put the review in the feedback field and supply improved chart arguments. Preserve accurate elements."
    )
    if review_note:
        review_prompt += f"\nRequired revision: {review_note}"
    (output / "reflection_prompt.txt").write_text(review_prompt, encoding="utf-8")
    review = ask_model(reviewer, review_prompt, chart_v1)
    (output / "reflection.txt").write_text(review, encoding="utf-8")
    code_v2, arguments = parse_chart_code(chart_code_from_response(review))
    (output / "chart_v2.py").write_text(code_v2 + "\n", encoding="utf-8")
    render_chart(arguments, summary, output / "chart_v2.png")
    (output / "run.json").write_text(json.dumps({
        "generator": generator, "reviewer": reviewer, "prompt_style": prompt_style, "review_note": review_note,
        "summary": summary,
    }, indent=2), encoding="utf-8")


def main():
    """Read run settings and start the four-stage workflow."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("coffee_sales.csv"))
    parser.add_argument("--out", type=Path, required=True, help="A new directory for this run.")
    parser.add_argument("--generator", default="qwen2.5-coder:1.5b")
    parser.add_argument("--reviewer", default="gemma3:4b")
    parser.add_argument("--prompt", choices=["basic", "guided"], default="basic")
    parser.add_argument("--review-note", default="", help="An explicit revision to test during reflection.")
    args = parser.parse_args()
    run_workflow(args.data, args.out, args.generator, args.reviewer, args.prompt, args.review_note)


if __name__ == "__main__":
    main()
