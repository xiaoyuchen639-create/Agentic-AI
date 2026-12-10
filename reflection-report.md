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
python reflection_lab.py --out results/basic --generator gemma3:4b
python reflection_lab.py --out results/guided --generator gemma3:4b --prompt guided
python reflection_lab.py --out results/alternate --generator gemma3:4b --prompt guided --reviewer qwen2.5vl:3b
```

The first two runs hold the models constant to compare prompts. The second and third hold the prompt and generation model constant to compare reviewers. Compare the two PNGs and the saved reflection in each directory. Record specific changes to titles, axis labels, chart layout, and color. Check the amounts and date ranges against the baseline.

## Live results

The runs used CPU inference in GitHub Codespaces through a local Ollama server. Gemma 3 4B generated V1 in each successful rerun because the Qwen2.5-Coder download was slower to recover after the Codespace restarted.

### Basic prompt, Gemma 3 review

Gemma 3 called the chart accurate and its labels clear. It suggested a lighter color and a title that mentions partial coverage. Its proposed plotting call retained the same title, vertical bars, axis label, and slate color, so V2 implements none of those suggestions. This run illustrates that useful feedback and a changed chart are separate outcomes.

[V1](results/basic/chart_v1.png) · [V2](results/basic/chart_v2.png) · [Raw reflection](results/basic/reflection.txt)

### Guided prompt, Gemma 3 review

The guided prompt changed V1's title to “Recorded Coffee Sales Q1 2024 vs 2025.” It also introduced “USD” on the axis despite the CSV containing no currency field. Gemma 3 called the labels appropriate, criticized the dark bar color, and suggested a grid and a bar-width adjustment. The renderer already adds a subtle grid and holds the bar width fixed. V2 retained all four plotting arguments, including USD. The two rendered files have the same checksum.

[V1](results/guided/chart_v1.png) · [V2](results/guided/chart_v2.png) · [Raw reflection](results/guided/reflection.txt)

### Guided prompt, Qwen2.5-VL review

Qwen2.5-VL received the same V1 image, plotting call, and review prompt as Gemma 3. It found the color contrast adequate, asked for clearer date labels, and suggested a legend conditional on multiple series. The chart has one series. It retained the unsupported USD label and returned the same plotting arguments. V1 and V2 match byte for byte.

[V1](results/alternate/chart_v1.png) · [V2](results/alternate/chart_v2.png) · [Raw reflection](results/alternate/reflection.txt)

The experiments show that a more specific generation prompt improved the title but introduced a currency error. Swapping reviewers changed the commentary without changing the rendered chart. The exact 2025 sum is 2,960.078, shown as 2,960.08 in each chart. The raw charts are preserved as experimental evidence.

### Guided prompt, targeted Gemma 3 review

I kept the V1 image, code, models, and generation prompt identical to the guided run. I added a required revision to the reflection prompt: remove USD because the CSV provides no currency. Gemma 3 identified the unsupported unit and changed the axis label from “Sales Amount (USD)” to “Sales Amount.” The chart type, title, color, and data remained the same. The PNG checksums differed, confirming an actual revision.

[V1](results/targeted/chart_v1.png) · [Improved V2](results/targeted/chart_v2.png) · [Raw reflection](results/targeted/reflection.txt)

To reproduce this run, use the guided command with a new output directory and append:

    --review-note "The CSV specifies no currency. The final label field must be exactly Sales amount. Remove USD from the chart label and preserve the title, chart kind, and color."

A concrete, verifiable correction led to a rendered change where the open-ended reviews had produced feedback only. This result is from one dataset and one run per configuration.

Model references: [Qwen2.5-Coder](https://ollama.com/library/qwen2.5-coder), [Gemma 3](https://ollama.com/library/gemma3), and [Qwen2.5-VL](https://ollama.com/library/qwen2.5vl).
