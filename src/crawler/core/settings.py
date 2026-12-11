"""Settings, read from environment variables only.

Every setting has a default that works inside docker compose, so a clean
checkout starts with one command and no `.env` file. Defaults that would
be secrets in a real deployment start with ``dev-only-``; the API warns
at start-up while any of them is in use.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_ONLY_PREFIX = "dev-only-"
REPOSITORY_URL = "https://github.com/Mariam-Srour2003/distributed-web-crawler"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    environment: str = "development"

    database_url: str = "postgresql+psycopg://crawler:dev-only-postgres@postgres:5432/crawler"
    redis_url: str = "redis://redis:6379/0"
    broker_url: str = "amqp://crawler:dev-only-rabbitmq@rabbitmq:5672//"

    sites_file: str = "config/sites.yaml"
    # The prompt files of the model jobs (a deliverable of the brief).
    prompts_dir: str = "prompts"
    # Which sites this worker takes: those fetched over plain HTTP, or
    # those that need a browser (decision D-054).
    worker_fetcher: Literal["http", "browser"] = "http"
    # What a worker container does: crawl pages, or one kind of pipeline
    # job (Phase 2, decision D-089). Each role has its own queues.
    worker_role: Literal["crawl", "pipeline", "embed", "answer", "extract"] = "crawl"
    places_file: str = "config/places.yaml"
    # The landmarks and projects the graph may use (P16), checked by hand.
    landmarks_file: str = "graph/landmarks.yaml"
    # Arabic names of the localities the sites write in Latin letters only;
    # aliases of the graph's Place nodes and of retrieval (P16 point 6).
    place_names_file: str = "config/place-names-ar.yaml"

    # Shown to every website in the User-Agent. The repository is public.
    crawler_contact: str = REPOSITORY_URL

    jwt_secret: str = "dev-only-jwt-secret"  # noqa: S105
    admin_username: str = "admin"
    admin_password: str = "dev-only-admin"  # noqa: S105
    viewer_username: str = "viewer"
    viewer_password: str = "dev-only-viewer"  # noqa: S105

    health_timeout_seconds: float = Field(default=2.0, gt=0)

    # --- Retries and dead letters (architecture, sections 4.5 and 7.3) ---
    max_attempts: int = Field(default=5, ge=1)
    max_unfinished_deliveries: int = Field(default=3, ge=1)
    backoff_base_seconds: float = Field(default=2.0, gt=0)
    backoff_cap_seconds: float = Field(default=300.0, gt=0)
    retry_after_cap_seconds: float = Field(default=600.0, gt=0)

    # --- Scheduler (architecture, sections 4.2 and 4.6) ---
    scheduler_tick_seconds: float = Field(default=1.0, gt=0)
    sweeper_interval_seconds: float = Field(default=5.0, gt=0)
    dispatch_batch_size: int = Field(default=500, ge=1)
    queued_republish_after_seconds: float = Field(default=120.0, gt=0)

    # --- Workers ---
    heartbeat_interval_seconds: float = Field(default=5.0, gt=0)
    heartbeat_ttl_seconds: int = Field(default=15, ge=2)
    task_soft_time_limit_seconds: int = Field(default=90, ge=1)
    task_hard_time_limit_seconds: int = Field(default=120, ge=1)

    # --- Politeness (architecture, section 7) ---
    # The bucket refills at this share of the configured rate, so that
    # rounding and network delay cannot push the real rate above the limit.
    # At 0.9, timing jitter used about 60% of the margin in measurements
    # at the test site; 0.85 leaves room for a busier machine.
    rate_safety_margin: float = Field(default=0.85, gt=0, le=1)
    robots_cache_seconds: int = Field(default=86400, ge=1)
    robots_failure_cache_seconds: int = Field(default=300, ge=1)

    # --- Circuit breaker (architecture, section 7.4) ---
    breaker_failures: int = Field(default=5, ge=1)
    breaker_window_seconds: int = Field(default=60, ge=1)
    breaker_cooldown_seconds: int = Field(default=60, ge=1)
    breaker_max_opens: int = Field(default=5, ge=1)

    # --- Listings (data model, sections 5 and 6) ---
    # A listing is marked removed after it was missing from this many
    # complete crawls in a row.
    removal_missing_crawls: int = Field(default=3, ge=1)
    # A rental price without a stated period, at or above these amounts,
    # is not taken for a monthly rent (decision D-036). Starting values.
    price_home_threshold: float = Field(default=10_000, gt=0)
    price_commercial_threshold: float = Field(default=25_000, gt=0)

    # --- Autoscaler (decision D-074) ---
    autoscale_enabled: bool = True
    autoscale_interval_seconds: float = Field(default=10.0, gt=0)
    autoscale_worker_min: int = Field(default=1, ge=0)
    autoscale_worker_max: int = Field(default=4, ge=1)
    autoscale_browser_min: int = Field(default=1, ge=0)
    autoscale_browser_max: int = Field(default=2, ge=1)
    autoscale_pipeline_min: int = Field(default=1, ge=0)
    autoscale_pipeline_max: int = Field(default=2, ge=1)
    autoscale_embed_min: int = Field(default=1, ge=0)
    autoscale_embed_max: int = Field(default=2, ge=1)
    autoscale_answer_min: int = Field(default=1, ge=0)
    autoscale_answer_max: int = Field(default=2, ge=1)
    # The backlog should be gone within this time.
    autoscale_target_seconds: float = Field(default=300.0, gt=0)
    autoscale_up_cooldown_seconds: float = Field(default=30.0, ge=0)
    autoscale_down_cooldown_seconds: float = Field(default=120.0, ge=0)
    autoscale_down_after_checks: int = Field(default=3, ge=1)
    # Seconds per page assumed for a site before any page was timed.
    autoscale_default_seconds: float = Field(default=1.0, gt=0)
    autoscale_lease_seconds: float = Field(default=30.0, gt=0)
    # A stopped worker finishes its task first: more than the hard time limit.
    autoscale_stop_grace_seconds: int = Field(default=130, ge=1)
    rabbitmq_api_url: str = "http://rabbitmq:15672"

    # --- Models (Phase 2, decision D-077) ---
    # Read only by the Phase 2 pipeline jobs, never by crawling or
    # cleaning. The defaults are local models: the system starts and
    # works with no key. "fake" serves tests and CI; "ollama" is built in
    # P12; "anthropic" waits for the decision on a paid key.
    llm_provider: Literal["fake", "ollama", "anthropic"] = "ollama"
    llm_model: str = "qwen3:8b"
    # The language model's context window, in tokens (Ollama's num_ctx).
    llm_context_tokens: int = Field(default=8192, ge=1024)
    embedding_provider: Literal["fake", "ollama"] = "ollama"
    embedding_model: str = "bge-m3"
    embedding_dimensions: int = Field(default=1024, gt=0)
    # Re-ranking of the hybrid candidates (P17, D-124): off by default, so
    # that the system starts with no re-ranker service and no download.
    reranker_provider: Literal["none", "fake", "bge-reranker"] = "none"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_url: str = "http://reranker:8000"
    # How many of the first fused hits the re-ranker scores.
    rerank_candidates: int = Field(default=20, ge=1, le=100)
    # Ollama's address; on Mariam's laptop the Ollama installed on
    # Windows, http://host.docker.internal:11434 (decision D-078).
    ollama_base_url: str = "http://ollama:11434"
    # Layers of the embedding model Ollama puts on the GPU; -1 lets
    # Ollama decide. 0 keeps bge-m3 on the CPU, beside the language
    # model on a small GPU: on a 6 GB card the two evict each other and
    # each swap costs 5 to 10 s (decision D-097).
    ollama_embed_num_gpu: int = Field(default=-1, ge=-1)
    # Only for llm_provider=anthropic; set it in .env, never commit it.
    anthropic_api_key: str = ""

    # --- Pipeline (Phase 2, P13) ---
    # Test sites are not indexed (decision D-081), except where the
    # scenario tests switch this on.
    index_test_sites: bool = False
    # Chunks sent to the embedding model in one call.
    embed_batch_size: int = Field(default=16, ge=1)
    # Tests only: the fake embedder waits this long per call.
    fake_embed_seconds: float = Field(default=0.0, ge=0)

    # --- Hybrid search and answers (Phase 2, P14, decisions D-091 to D-093) ---
    # The chunking setting that searches and answers read.
    rag_setting: Literal["large", "small"] = "large"
    # Candidates taken from each side (keywords, vectors) before fusion.
    rag_candidates: int = Field(default=50, ge=1, le=500)
    # The constant of reciprocal rank fusion: score = sum of 1 / (k + rank).
    rrf_k: int = Field(default=60, ge=1)
    # Chunks given to the model as sources, and the share one site may
    # fill when two or more sites have hits.
    rag_context_chunks: int = Field(default=8, ge=1, le=20)
    rag_max_site_share: float = Field(default=0.5, gt=0, le=1)
    # Each site's closest chunks (within rag_max_distance) that join the
    # vector candidates even below the top N, so that the balance above
    # has other sites to choose from.
    rag_site_floor: int = Field(default=3, ge=0, le=20)
    # Refusal before any model call: no keyword hit and no chunk closer
    # than this cosine distance (calibrated on lr-dev, D-092).
    rag_max_distance: float = Field(default=0.38, gt=0, le=2)
    # The keyword side also searches the other spellings of a locality the
    # question names (Arabic and Latin), from the graph's names (P16 point 6).
    rag_place_names: bool = True
    # How long a search waits for its query vector before it falls back
    # to keywords only (D-091).
    query_wait_seconds: float = Field(default=20.0, gt=0)
    answer_max_tokens: int = Field(default=700, ge=50)

    # --- The knowledge graph (Phase 2, P16) ---
    # The chunks of this setting are read by the `extract` job.
    graph_setting: Literal["large", "small"] = "large"
    # The optional link layer (P17, D-126): graph answers also take the
    # listings shown next to one reached by NEAR or IN_PROJECT. Off by default.
    graph_link_edges: bool = False
    # A cut-off answer is asked for once more, then rejected (P12 spike:
    # the two invalid answers of 50 were repetition loops at 1,500 tokens).
    extract_max_tokens: int = Field(default=800, ge=100)
    # One extraction is up to two model calls of about a minute each on
    # a laptop GPU: the extract worker gets its own time limits.
    extract_soft_time_limit_seconds: int = Field(default=420, ge=1)
    extract_hard_time_limit_seconds: int = Field(default=480, ge=1)
    # An answer is up to two model calls (the second when the first has a
    # fault that is worth asking again for). On a laptop GPU a call with
    # 4,400 tokens of sources took 78 s: with the common limit of 90 s
    # the job was ended and started again three times (seen 2026-12-10).
    answer_soft_time_limit_seconds: int = Field(default=240, ge=1)
    answer_hard_time_limit_seconds: int = Field(default=270, ge=1)

    @property
    def user_agent(self) -> str:
        return f"lebanon-rentals-crawler/0.1 (+{self.crawler_contact})"

    @property
    def dev_only_values(self) -> list[str]:
        """Names of settings that still hold a development-only default."""
        candidates = {
            "database_url": self.database_url,
            "broker_url": self.broker_url,
            "jwt_secret": self.jwt_secret,
            "admin_password": self.admin_password,
            "viewer_password": self.viewer_password,
        }
        return sorted(name for name, value in candidates.items() if DEV_ONLY_PREFIX in value)


@lru_cache
def get_settings() -> Settings:
    return Settings()
