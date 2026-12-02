"""The sample export, from documents stored by a real crawl of the test site.

The editable catalogue writes phone numbers, an e-mail address and
contact links on every listing page. None of it may leave the system.
"""

import json

import pytest
from sqlalchemy import text

from crawler.core.db import session_scope
from crawler.core.export import ExportError, contacts_in, write_export

SITE = "testsite_edit"


@pytest.fixture
def crawled(system):
    system.forget(SITE)
    system.crawl(SITE)
    return system


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_the_export_holds_cleaned_documents_and_no_contact_detail(crawled, tmp_path):
    manifest = write_export(tmp_path, per_site=100, sites=[SITE])

    documents = read(tmp_path / f"documents-{SITE}.jsonl")
    assert manifest["files"][f"documents-{SITE}.jsonl"] == len(documents) == 4
    assert manifest["checks"] == {
        "contact_details_found": 0,
        "texts_checked": manifest["checks"]["texts_checked"],
        "raw_html_included": False,
    }
    for document in documents:
        # The fields of the brief.
        for name in ("id", "url", "site", "title", "blocks", "content_hash", "crawl_time"):
            assert document[name], name
        assert document["version"] >= 1
        assert contacts_in(document) == []
        # The pages had "[removed]" where their numbers were.
        assert "[removed]" in json.dumps(document["blocks"])

    exported = "".join(path.read_text(encoding="utf-8") for path in tmp_path.iterdir())
    for gone in ("office@example.com", "tel:", "mailto:", "wa.me", "t.me/", "<html", "<script"):
        assert gone not in exported, gone


def test_the_export_refuses_to_write_anything_if_a_contact_detail_slipped_through(
    crawled, tmp_path
):
    with session_scope() as session:
        session.execute(
            text(
                "UPDATE document_versions v SET text = v.text || ' Call 70 000 000.', "
                "blocks = v.blocks || CAST(:block AS jsonb) "
                "FROM documents d WHERE d.id = v.document_id AND d.site_key = :site "
                "AND d.url LIKE '%/edit/item/3'"
            ),
            {"site": SITE, "block": '[{"type": "paragraph", "text": "Call 70 000 000."}]'},
        )

    with pytest.raises(ExportError, match="contact details found, nothing written"):
        write_export(tmp_path / "out", per_site=100, sites=[SITE])

    assert not (tmp_path / "out").exists()
