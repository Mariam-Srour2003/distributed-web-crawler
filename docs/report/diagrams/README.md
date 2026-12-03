# Diagrams of the report

| Diagram | Source | Image used in the report | Vector copy |
|---------|--------|--------------------------|-------------|
| Containers | `architecture.mmd` | `architecture.png` | `architecture.svg` |
| The life of a URL | `url-life.mmd` | `url-life.png` | `url-life.svg` |
| A worker killed mid-job | `crash-sequence.mmd` | `crash-sequence.png` | `crash-sequence.svg` |
| Main tables (data model) | `data-model.mmd` | `data-model.png` | `data-model.svg` |

The sources are Mermaid. The PNG and SVG files were drawn from them
with mermaid.ink on 2026-12-03. The report links the PNG files: the
SVG files use HTML labels, which some PDF exporters drop.

After changing a source, draw both images again, for example with the
Mermaid command-line tool in a container, in this folder:

```sh
docker run --rm -u 0 -v "$PWD:/data" minlag/mermaid-cli:11.4.2 -i /data/url-life.mmd -o /data/url-life.png -b white -w 2000
```

The benchmark chart (figure 5) is `../../evidence/benchmark.svg`, drawn
by `scripts/benchmark_chart.py`.
