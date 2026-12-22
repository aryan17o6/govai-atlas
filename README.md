# GovAI Atlas

**One open, searchable dataset of the AI and algorithmic systems that governments say they use.**

**Website: https://aryan17o6.github.io/govai-atlas/**

Several governments now publish registers of the AI and algorithms they run: the United States, Canada, the Netherlands and the United Kingdom among them. Each register uses its own format, its own words and its own website. GovAI Atlas fetches them every week, converts every entry into one common format, and publishes the result as CSV, JSON Lines and a searchable website.

As of December 2026 that is about **5,900 systems** from four national registers, from fraud detection and benefit triage to chatbots and translation tools.

[![CI](https://github.com/aryan17o6/govai-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/aryan17o6/govai-atlas/actions/workflows/ci.yml)
[![Refresh](https://github.com/aryan17o6/govai-atlas/actions/workflows/refresh.yml/badge.svg)](https://github.com/aryan17o6/govai-atlas/actions/workflows/refresh.yml)

## Get the data

| File | What it is |
|---|---|
| [`data/records.csv`](data/records.csv) | Every system, one row each, in the common format |
| [`data/records.jsonl`](data/records.jsonl) | The same, as JSON Lines, with source-specific extras |
| [`data/summary.json`](data/summary.json) | Counts per country: total, in use, high-impact, generative AI |
| [`data/sources.json`](data/sources.json) | Each register: publisher, licence, record count, when it was last fetched |
| [`data/by_source/`](data/by_source) | One file per register; the git history shows every change week by week |

The website is published with GitHub Pages from the same files.

## Sources

| Country | Register | Publisher | Licence |
|---|---|---|---|
| United States | [Federal Agency AI Use Case Inventory (2025)](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory) | Office of Management and Budget | U.S. Government work |
| Canada | [Government of Canada AI Register (MVP)](https://open.canada.ca/data/en/dataset/fcbc0200-79ba-4fa4-94a6-00e32facea6b) | Treasury Board of Canada Secretariat | Open Government Licence – Canada |
| Netherlands | [Algoritmeregister](https://algoritmes.overheid.nl) | Ministry of the Interior and Kingdom Relations | Text reuse permitted ([terms](https://algoritmes.overheid.nl/nl/footer/copyright)) |
| United Kingdom | [Algorithmic Transparency Recording Standard records](https://www.gov.uk/algorithmic-transparency-records) | Government Digital Service | Open Government Licence v3.0 |

Contains public sector information licensed under the Open Government Licence v3.0 (UK) and the Open Government Licence – Canada.

## The common format

| Field | Meaning |
|---|---|
| `id` | `<source>:<record id>`, stable across runs |
| `country`, `level` | ISO country code; `national`, `regional` or `local` |
| `name`, `organisation` | As published |
| `description`, `purpose` | As published, in the original language (`language`) |
| `status` | `in_use`, `pilot`, `in_development`, `retired` or `unknown`; the original value is in `status_raw` |
| `high_impact` | `true` only when the **government itself** labels the system high-impact, impactful or high-risk; `null` when the register has no such label |
| `techniques`, `topic` | As published (for example "Generative AI", "computer-vision") |
| `vendor`, `developed_by` | Supplier name and in-house, vendor, mixed or open source, where published |
| `personal_data` | Whether the register says personal data is involved, where it says so |
| `started`, `published` | Year (or year-month) the system started; date the record was published |
| `url` | Official page for the record, when the register has one |

### How each register is mapped

* **United States.** Development stage: Deployed → in use, Pilot → pilot, Pre-deployment → in development, Retired → retired. "High-impact" is OMB's own label; "Presumed high-impact, but not high-impact" counts as not high-impact. Many agencies leave the `id` column empty, and short ids repeat across agencies, so ids are prefixed with the agency code and rows without one get a stable id from their content.
* **Canada.** The register has no impact label, so `high_impact` is always empty. The newest CSV is found through the open-data portal API, because the file name changes with each release.
* **Netherlands.** "Hoog-risico AI-systeem" (high-risk AI system) and "Impactvolle algoritmes" (impactful algorithms) both count as high-impact; `extra.high_risk_ai` marks the first. Organisation codes give the level: municipalities are local; provinces and water authorities are regional. Text stays in Dutch.
* **United Kingdom.** Records are listed through the GOV.UK search API and their metadata read from the content API. Phases: production → in use; private and public beta → pilot; discovery and alpha → in development; retired → retired.

### What the dataset does not do

* It does not judge, score or rank any system. Every field comes from the government's own register.
* It does not translate. Dutch entries are in Dutch.
* It removes contact email addresses, including any that appear inside free text.
* A register is only as complete as what the government chose to publish. Counts compare disclosure, not actual AI use.

## Run it yourself

```console
pip install git+https://github.com/aryan17o6/govai-atlas
govai-atlas build --data data           # fetch all four registers (polite: 1 request per second)
govai-atlas build --only us_federal     # refresh one register
govai-atlas stats                       # counts per country
govai-atlas site --data data --out site # build the static website
govai-atlas sources                     # list registers and licences
```

If a register cannot be reached, its previous records are kept and `sources.json` marks it `stale`, so one site being down never empties the atlas.

## Add a country

Each register is one small module in [`src/govai_atlas/sources/`](src/govai_atlas/sources) with `META`, `fetch(http)` and `parse(raw)`. Candidates with public registers include France, Scotland, Norway, New York City, Helsinki and Amsterdam. Pull requests with a fixture and a test are welcome.

## Independence

GovAI Atlas is an independent project. It is not affiliated with, or endorsed by, any government or agency whose data it republishes.

## Licence

Code: MIT. Data: under each register's own licence, listed above.
