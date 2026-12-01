"""Documents, versions, listings, links, rejects, page events and places.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")
TS = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column("pages", sa.Column("removed_at", TS))
    op.add_column("pages", sa.Column("card_hash", sa.String(64)))

    op.create_table(
        "places",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("parent_id", sa.Integer, sa.ForeignKey("places.id")),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("name_en", sa.String(128), nullable=False),
        sa.Column("name_ar", sa.String(128)),
        sa.Column("source", sa.String(64), nullable=False, server_default="seed"),
    )
    op.create_table(
        "place_aliases",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "place_id", sa.Integer, sa.ForeignKey("places.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("alias", sa.String(160), nullable=False),
        sa.Column("alias_normalized", sa.String(160), nullable=False),
        sa.Column("source", sa.String(64), nullable=False, server_default="seed"),
        sa.UniqueConstraint("place_id", "alias_normalized", name="uq_place_aliases_once"),
    )
    op.create_index("ix_place_aliases_alias_normalized", "place_aliases", ["alias_normalized"])

    op.create_table(
        "documents",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "page_id",
            sa.BigInteger,
            sa.ForeignKey("pages.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("site_ref", sa.String(128)),
        sa.Column("variant_group", sa.String(200)),
        sa.Column("lang", sa.String(8)),
        sa.Column("current_version", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", TS, nullable=False, server_default=NOW),
    )
    op.create_index("ix_documents_site_key", "documents", ["site_key"])
    op.create_index("ix_documents_variant_group", "documents", ["variant_group"])

    op.create_table(
        "document_versions",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "document_id",
            sa.BigInteger,
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("blocks", postgresql.JSONB, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("fields", postgresql.JSONB, nullable=False),
        sa.Column("field_sources", postgresql.JSONB, nullable=False),
        sa.Column("lang", sa.String(8)),
        sa.Column("crawl_id", sa.Integer),
        sa.Column("fetch_id", sa.BigInteger, nullable=False),
        sa.Column("raw_body_hash", sa.String(64), nullable=False),
        sa.Column("extractor_version", sa.String(16), nullable=False),
        sa.Column("change_source", sa.String(16), nullable=False, server_default="content"),
        sa.Column("created_at", TS, nullable=False),
        sa.UniqueConstraint("document_id", "version", name="uq_versions_document_version"),
        sa.UniqueConstraint(
            "document_id", "fetch_id", "extractor_version", name="uq_versions_document_fetch"
        ),
    )

    op.create_table(
        "listings",
        sa.Column(
            "document_id",
            sa.BigInteger,
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("offer_type", sa.String(16), nullable=False),
        sa.Column("also_for_sale", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("property_type", sa.String(32)),
        sa.Column("price_amount", sa.Float),
        sa.Column("price_currency", sa.String(3)),
        sa.Column("price_period", sa.String(16)),
        sa.Column("price_monthly", sa.Float),
        sa.Column("bedrooms", sa.Integer),
        sa.Column("bathrooms", sa.Integer),
        sa.Column("parking", sa.Integer),
        sa.Column("area_m2", sa.Float),
        sa.Column("floor", sa.String(64)),
        sa.Column("furnished", sa.Boolean),
        sa.Column("reference", sa.String(128)),
        sa.Column("date_posted", sa.String(10)),
        sa.Column("date_modified", sa.String(10)),
        sa.Column("location_text", sa.Text),
        sa.Column("latitude", sa.Float),
        sa.Column("longitude", sa.Float),
        sa.Column("place_id", sa.Integer, sa.ForeignKey("places.id")),
        sa.Column("place_match_method", sa.String(32)),
        sa.Column("place_matched_at", TS),
        sa.Column("field_sources", postgresql.JSONB, nullable=False, server_default="{}"),
    )
    op.create_index("ix_listings_site_key", "listings", ["site_key"])
    op.create_index("ix_listings_property_type", "listings", ["property_type"])
    op.create_index("ix_listings_place_id", "listings", ["place_id"])

    op.create_table(
        "links",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "source_page_id",
            sa.BigInteger,
            sa.ForeignKey("pages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target_url", sa.Text, nullable=False),
        sa.Column("target_url_hash", sa.String(64), nullable=False),
        sa.Column("link_text", sa.Text, nullable=False, server_default=""),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("followed", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("first_seen_at", TS, nullable=False),
        sa.Column("last_seen_at", TS, nullable=False),
        sa.Column("last_seen_crawl_id", sa.Integer),
        sa.Column("present", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("source_page_id", "target_url_hash", name="uq_links_source_target"),
    )
    op.create_index("ix_links_target_url_hash", "links", ["target_url_hash"])

    op.create_table(
        "extraction_rejects",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("fetch_id", sa.BigInteger, nullable=False),
        sa.Column("page_id", sa.BigInteger),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("details", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("extractor_version", sa.String(16), nullable=False),
        sa.Column("created_at", TS, nullable=False, server_default=NOW),
        sa.UniqueConstraint("fetch_id", "extractor_version", name="uq_rejects_fetch_extractor"),
    )

    op.create_table(
        "page_events",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "page_id", sa.BigInteger, sa.ForeignKey("pages.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("crawl_id", sa.Integer, nullable=False),
        sa.Column("event", sa.String(16), nullable=False),
        sa.Column("at", TS, nullable=False, server_default=NOW),
        sa.UniqueConstraint("page_id", "crawl_id", "event", name="uq_page_events_once"),
    )
    op.create_index("ix_page_events_page_id", "page_events", ["page_id"])


def downgrade() -> None:
    op.drop_table("page_events")
    op.drop_table("extraction_rejects")
    op.drop_table("links")
    op.drop_table("listings")
    op.drop_table("document_versions")
    op.drop_table("documents")
    op.drop_table("place_aliases")
    op.drop_table("places")
    op.drop_column("pages", "card_hash")
    op.drop_column("pages", "removed_at")
