"""add resume analysis tables

Revision ID: a0d7b23bf413
Revises: 005
Create Date: 2026-12-06 09:52:34.712176

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'a0d7b23bf413'
down_revision: Union[str, None] = '005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create analysis status enum
    op.execute("CREATE TYPE analysis_status_enum AS ENUM ('pending', 'completed', 'failed')")
    
    # Create resume_analyses table
    op.create_table(
        'resume_analyses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('resume_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=True),
        sa.Column('professional_headline', sa.String(length=500), nullable=True),
        sa.Column('professional_summary', sa.Text(), nullable=True),
        sa.Column('skills', sa.JSON(), nullable=True),
        sa.Column('experience', sa.JSON(), nullable=True),
        sa.Column('projects', sa.JSON(), nullable=True),
        sa.Column('education', sa.JSON(), nullable=True),
        sa.Column('analysis_status', sa.Enum('pending', 'completed', 'failed', name='analysis_status_enum'), nullable=False, server_default='pending'),
        sa.Column('analysis_error', sa.Text(), nullable=True),
        sa.Column('analyzed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('resume_id', name='uq_resume_analysis_resume_id'),
    )
    
    # Create indexes
    op.create_index('ix_resume_analyses_resume_id', 'resume_analyses', ['resume_id'])
    op.create_index('ix_resume_analyses_user_id', 'resume_analyses', ['user_id'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_resume_analyses_user_id', table_name='resume_analyses')
    op.drop_index('ix_resume_analyses_resume_id', table_name='resume_analyses')
    
    # Drop table
    op.drop_table('resume_analyses')
    
    # Drop enum
    op.execute("DROP TYPE analysis_status_enum")
