"""Create persisted interview preparation results."""

from alembic import op
import sqlalchemy as sa

revision = "20261206_03"
down_revision = "20261206_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "interview_preparations",
        sa.Column("resume_id", sa.String(length=36), nullable=False),
        sa.Column("job_match_id", sa.String(length=36), nullable=True),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("difficulty", sa.String(length=20), nullable=False),
        sa.Column("question_count", sa.Integer(), nullable=False),
        sa.Column("questions", sa.JSON(), nullable=False),
        sa.Column("disclaimer", sa.String(length=500), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["resume_id"],
            ["resumes.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["job_match_id"],
            ["job_matches.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("resume_id"),
    )
    op.create_index(
        "ix_interview_preparations_job_match_id",
        "interview_preparations",
        ["job_match_id"],
        unique=False,
    )
    op.create_index(
        "ix_interview_preparations_generated_at",
        "interview_preparations",
        ["generated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_interview_preparations_generated_at",
        table_name="interview_preparations",
    )
    op.drop_index(
        "ix_interview_preparations_job_match_id",
        table_name="interview_preparations",
    )
    op.drop_table("interview_preparations")
