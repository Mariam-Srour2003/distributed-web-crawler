# P12 spike scripts (throwaway)

These scripts produced the numbers in `docs/architecture/phase2-spike.md`.
They are **throwaway**: P13 replaces the chunker, P16 the extraction job,
the validation and the graph. Only `crawler.models.providers.ollama` (the
real providers behind the model interface) is kept.

They read a JSON-lines export of the current versions in `lr-dev`
(read-only), kept outside the repository because it holds the crawled
text. Every script takes that folder as its first argument.

| Script | What it measures |
|---|---|
| `chunks.py` | The trial chunker (headings path, boilerplate rules) and the samples |
| `embed_trial.py` | bge-m3: seconds per chunk, estimate for the dataset, 5 nearest-neighbour checks |
| `extract_trial.py` | qwen3:8b with the draft ontology on 50 chunks: JSON validity, counts, time, tokens |
| `chains.py` | The multi-hop chains of the plan's section 6, looked for in the extraction output |
