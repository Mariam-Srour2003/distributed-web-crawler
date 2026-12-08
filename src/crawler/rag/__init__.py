"""Hybrid search and cited answers (Phase 2, P14; brief Part A, items 4 to 6).

- `fusion`: reciprocal rank fusion of the keyword and vector rankings.
- `retrieve`: the two rankings from PostgreSQL, one hit per property.
- `context`: the sources an answer is given, balanced across sites.
- `citations`: the check of an answer's citations against its sources.
- `prompts`: the prompt files in `prompts/`.
- `query`: the vector of a search's text, through a `query` job.
- `answer`: the `answer` job.

No model is called inside an API request (decision D-091): the API reads
cached vectors and waits for jobs; the models run in the workers.
"""
