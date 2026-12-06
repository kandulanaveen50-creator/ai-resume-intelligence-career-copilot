"""Create persisted job match results."""

from alembic import op
import sqlalchemy as sa

revision = "20261205_02"
down_revision = "20261205_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_matches",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("resume_id", sa.String(length=36), nullable=False),
        sa.Column("job_title", sa.String(length=255), nullable=True),
        sa.Column("company", sa.String(length=255), nullable=True),
        sa.Column("job_description", sa.Text(), nullable=False),
        sa.Column("extracted_job_skills", sa.JSON(), nullable=False),
        sa.Column("matched_skills", sa.JSON(), nullable=False),
        sa.Column("missing_required_skills", sa.JSON(), nullable=False),
        sa.Column("missing_preferred_skills", sa.JSON(), nullable=False),
        sa.Column("missing_unspecified_skills", sa.JSON(), nullable=False),
        sa.Column("partially_matched_skills", sa.JSON(), nullable=False),
        sa.Column("keyword_matches", sa.JSON(), nullable=False),
        sa.Column("missing_keywords", sa.JSON(), nullable=False),
        sa.Column("tfidf_score", sa.Float(), nullable=False),
        sa.Column("semantic_score", sa.Float(), nullable=True),
        sa.Column("skill_coverage_score", sa.Float(), nullable=False),
        sa.Column("final_compatibility_score", sa.Float(), nullable=False),
        sa.Column("scoring_weights", sa.JSON(), nullable=False),
        sa.Column("score_explanation", sa.JSON(), nullable=False),
        sa.Column("recommendations", sa.JSON(), nullable=False),
        sa.Column("model_name", sa.String(length=255), nullable=True),
        sa.Column("matching_method", sa.String(length=100), nullable=False),
        sa.Column("semantic_status", sa.String(length=30), nullable=False),
        sa.Column("semantic_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_job_matches_resume_id", "job_matches", ["resume_id"], unique=False)
    op.create_index("ix_job_matches_created_at", "job_matches", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_job_matches_created_at", table_name="job_matches")
    op.drop_index("ix_job_matches_resume_id", table_name="job_matches")
    op.drop_table("job_matches")
