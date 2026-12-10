# Agentic AI — Reflection on Chart Generation

## Objective

Generate a draft chart, render it, and ask a vision-language model to review both the image and the plotting call. Render a revised chart from the review. The task compares recorded first-quarter coffee sales for 2024 and 2025.

## Changes

I added a command-line workflow using local Ollama models so the lab can run without a paid API key. The workflow has basic and guided prompts. The guided version explicitly asks for an accurate title, a meaningful axis label, and visual contrast. Each model returns structured chart arguments. The script converts them into a single validated Python plotting call that controls the chart layout, title, axis label, and color. The renderer owns the data and date annotations, so model revisions preserve the calculated sales totals.

## Function-by-function explanation

| Function | Role |
|---|---|
| `summarize_sales` | Reads the CSV, selects Q1 records in both years, sums prices using decimal arithmetic, and records first and last observed dates and transaction counts. |
| `ask_model` | Sends a prompt to a local Ollama model. For reflection it also sends the V1 PNG as a base64 image. |
| `chart_code_from_response` | Converts JSON chart arguments into a tagged Python plotting call. |
| `parse_chart_code` | Extracts the tagged Python expression and validates that it is one plotting call with four literal strings. |
| `render_chart` | Executes the validated request through Matplotlib, labels exact values and date ranges, and saves the chart as a PNG. |
| `run_workflow` | Generates and saves V1 code, renders the V1 chart, requests image-and-code feedback, saves the response and revised code, and renders V2. |
| `main` | Parses command-line options and runs the workflow in a new output directory. |

## Verified data baseline

| Year | Recorded period | Transactions | Sales amount |
|---|---|---:|---:|
| 2024 | March 1–31 | 206 | 705.02 |
| 2025 | January 2–March 23 | 943 | 2,960.08 |

The dataset contains partial Q1 coverage in both years. The baseline PNG was made directly from the CSV.

## First attempt

All three initial runs returned a raw Matplotlib call from Qwen2.5-Coder. The parser rejected the responses before chart rendering. I added an Ollama JSON schema to constrain the model to valid chart options. The original prompts and responses are saved in runs/.

## Experiment setup

With Python 3.10+ and the local Ollama server running, install the dependency and download the three models:

```sh
python -m pip install -r requirements-reflection.txt
ollama pull qwen2.5-coder:1.5b
ollama pull gemma3:4b
ollama pull qwen2.5vl:3b
```

```sh
python reflection_lab.py --out runs/basic
python reflection_lab.py --out runs/guided --prompt guided
python reflection_lab.py --out runs/alternate --prompt guided --reviewer qwen2.5vl:3b
```

The first two runs hold the models constant to compare prompts. The second and third hold the prompt and generation model constant to compare reviewers. Compare the two PNGs and the saved reflection in each directory. Record specific changes to titles, axis labels, chart layout, and color. Check the amounts and date ranges against the baseline.

The original real-model generation attempts are recorded in runs/. Post-fix experiments are in progress in GitHub Codespaces. The baseline is verified, and the completed reruns will add V1, V2, and model feedback.

Model references: [Qwen2.5-Coder](https://ollama.com/library/qwen2.5-coder), [Gemma 3](https://ollama.com/library/gemma3), and [Qwen2.5-VL](https://ollama.com/library/qwen2.5vl).
