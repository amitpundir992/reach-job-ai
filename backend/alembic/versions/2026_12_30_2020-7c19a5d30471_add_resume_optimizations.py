"""Add persisted job-specific resume optimizations."""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "7c19a5d30471"
down_revision: Union[str, None] = "335af3e59295"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resume_optimizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("resume_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_match_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_hash", sa.String(length=64), nullable=False),
        sa.Column("suggestions", sa.JSON(), nullable=False),
        sa.Column("missing_keywords", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_match_id"], ["job_matches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "resume_id", "job_match_id", "source_hash", name="uq_resume_optimization_source"
        ),
    )
    op.create_index("ix_resume_optimizations_resume_id", "resume_optimizations", ["resume_id"])
    op.create_index(
        "ix_resume_optimizations_job_match_id", "resume_optimizations", ["job_match_id"]
    )
    op.create_index("ix_resume_optimizations_user_id", "resume_optimizations", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_resume_optimizations_user_id", table_name="resume_optimizations")
    op.drop_index("ix_resume_optimizations_job_match_id", table_name="resume_optimizations")
    op.drop_index("ix_resume_optimizations_resume_id", table_name="resume_optimizations")
    op.drop_table("resume_optimizations")
