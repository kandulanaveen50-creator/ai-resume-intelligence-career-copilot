"""Create persisted resume improvement analyses."""

from alembic import op
import sqlalchemy as sa

revision = "20261206_02"
down_revision = "20261206_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resume_improvements",
        sa.Column("resume_id", sa.String(length=36), nullable=False),
        sa.Column("summary", sa.JSON(), nullable=False),
        sa.Column("sections", sa.JSON(), nullable=False),
        sa.Column("disclaimer", sa.String(length=500), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("resume_id"),
    )
    op.create_index(
        "ix_resume_improvements_generated_at",
        "resume_improvements",
        ["generated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_resume_improvements_generated_at",
        table_name="resume_improvements",
    )
    op.drop_table("resume_improvements")
