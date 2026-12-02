from xxlimited import Str

from sqlalchemy import (Integer, String,BigInteger,Uuid,
                        Index,ForeignKey,
                        CheckConstraint,
                        UniqueConstraint)
from uuid import UUID

from sqlalchemy.util import map_bits
from db.models.mixins import UUIDMixins,TimestampMixins
from db import Organization,User

from db.base import Base
from sqlalchemy.orm import Mapped,mapped_column,relationship

class Document(Base,UUIDMixins,TimestampMixins):
    __tablename__="documents"
    __table_args__=(
        CheckConstraint(
            "status IN ('uploaded','indexed','queued','processing','failed')",
            name="valid_document_status"
        ),
        Index("ix_documents_organization_created",
              "organization_id","created_at"),
        Index(
            "ix_documents_organization_status",
            "organization_id",
            "status",
        ),
    )

    organization_id : Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("organizations.id",ondelete="CASCADE"),
        nullable=False
    )

    uploaded_by_user_id : Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id",ondelete="RESTRICT")
    )

    original_filename : Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    storage_key : Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    content_type : Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_size : Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )
    checksum_sha256 : Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )
    status : Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="uploaded",
        server_default="uploaded"
    )

    error_message : Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )