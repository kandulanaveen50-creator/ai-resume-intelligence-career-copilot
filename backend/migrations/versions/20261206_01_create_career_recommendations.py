"""Create persisted career recommendation results."""

from alembic import op
import sqlalchemy as sa

revision = "20261206_01"
down_revision = "20261205_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "career_recommendations",
        sa.Column("resume_id", sa.String(length=36), nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("resume_id"),
    )
    op.create_index(
        "ix_career_recommendations_generated_at",
        "career_recommendations",
        ["generated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_career_recommendations_generated_at",
        table_name="career_recommendations",
    )
    op.drop_table("career_recommendations")
