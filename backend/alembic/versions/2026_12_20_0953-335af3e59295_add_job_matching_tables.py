"""add_job_matching_tables

Revision ID: 335af3e59295
Revises: f5bb7f0a962e
Create Date: 2026-12-20 09:53:34.152697

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '335af3e59295'
down_revision: Union[str, None] = 'f5bb7f0a962e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create job_matches table
    op.create_table(
        'job_matches',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('resume_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('job_title', sa.String(length=500), nullable=False),
        sa.Column('company_name', sa.String(length=255), nullable=True),
        sa.Column('job_description', sa.Text(), nullable=False),
        sa.Column('required_skills', sa.JSON(), nullable=True),
        sa.Column('preferred_skills', sa.JSON(), nullable=True),
        sa.Column('required_experience_years', sa.Integer(), nullable=True),
        sa.Column('required_education', sa.String(length=255), nullable=True),
        sa.Column('matched_required_skills', sa.JSON(), nullable=True),
        sa.Column('matched_preferred_skills', sa.JSON(), nullable=True),
        sa.Column('missing_required_skills', sa.JSON(), nullable=True),
        sa.Column('missing_preferred_skills', sa.JSON(), nullable=True),
        sa.Column('experience_match_analysis', sa.Text(), nullable=True),
        sa.Column('education_match_analysis', sa.Text(), nullable=True),
        sa.Column('required_skills_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('preferred_skills_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('experience_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('education_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('overall_match_score', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('recommendations', sa.Text(), nullable=True),
        sa.Column('strengths', sa.JSON(), nullable=True),
        sa.Column('gaps', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    
    # Create indexes
    op.create_index('ix_job_matches_resume_id', 'job_matches', ['resume_id'])
    op.create_index('ix_job_matches_user_id', 'job_matches', ['user_id'])
    op.create_index('ix_job_matches_user_created', 'job_matches', ['user_id', 'created_at'])
    op.create_index('ix_job_matches_resume_created', 'job_matches', ['resume_id', 'created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_job_matches_resume_created', table_name='job_matches')
    op.drop_index('ix_job_matches_user_created', table_name='job_matches')
    op.drop_index('ix_job_matches_user_id', table_name='job_matches')
    op.drop_index('ix_job_matches_resume_id', table_name='job_matches')
    
    # Drop table
    op.drop_table('job_matches')

