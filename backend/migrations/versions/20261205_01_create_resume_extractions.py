"""Create persisted resume extraction results."""

from alembic import op
import sqlalchemy as sa

revision = "20261205_01"
down_revision = "20261204_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resume_extractions",
        sa.Column("resume_id", sa.String(length=36), nullable=False),
        sa.Column("processing_status", sa.String(length=20), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("normalized_text", sa.Text(), nullable=True),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("extraction_metadata", sa.JSON(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(length=60), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("resume_id"),
    )
    op.create_index(
        "ix_resume_extractions_processing_status",
        "resume_extractions",
        ["processing_status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_resume_extractions_processing_status",
        table_name="resume_extractions",
    )
    op.drop_table("resume_extractions")
