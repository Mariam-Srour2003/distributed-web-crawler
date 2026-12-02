# Diagrams of the report

The three diagrams are written in Mermaid (`*.mmd`). GitHub draws them
inside `../report.md`. For the PDF, draw SVG copies with the Mermaid
command-line tool in a container (one download of about 1 GB, with its
own Chromium):

```sh
docker run --rm -u 0 -v "$PWD:/data" minlag/mermaid-cli:11.4.2 -i /data/architecture.mmd -o /data/architecture.svg -b white
docker run --rm -u 0 -v "$PWD:/data" minlag/mermaid-cli:11.4.2 -i /data/url-life.mmd -o /data/url-life.svg -b white
docker run --rm -u 0 -v "$PWD:/data" minlag/mermaid-cli:11.4.2 -i /data/crash-sequence.mmd -o /data/crash-sequence.svg -b white
```

Run them in this folder (`docs/report/diagrams`). The data model
diagram (figure 4) and the benchmark chart (figure 5) need no tool: the
first is drawn by GitHub, the second is `../../evidence/benchmark.svg`.
