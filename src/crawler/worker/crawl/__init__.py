"""The crawl job, in small modules (P11 split of `worker/job.py`).

- `task`: the task as a job (claim, lock, exits) over the shared lifecycle
- `run`: the steps before the fetch (robots.txt, pauses, tokens), the fetch
- `politeness`: robots.txt, conditional requests, a rendered page's requests
- `outcome`: what the answer means for the task
- `discover`: new tasks from list pages and language versions
- `store`: the request, the body, the page and the document
"""
