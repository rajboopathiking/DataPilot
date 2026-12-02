from db import Document

def test_document_model_has_table_name():
    assert Document.__tablename__ == "documents"

def test_document_has_tenant_ownership():
    assert "organization_id" in Document.__table__.columns
    assert "uploaded_by_user_id" in Document.__table__.columns

def test_document_has_ingestion_fields():
    expected_columns = {
        "original_filename",
        "storage_key",
        "content_type",
        "file_size",
        "checksum_sha256",
        "status",
        "error_message",
    }

    assert expected_columns.issubset(
        set(Document.__table__.columns.keys())
    )