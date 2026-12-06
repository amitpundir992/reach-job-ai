"""add resume tables

Revision ID: 005
Revises: 004
Create Date: 2024-12-06 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '005'
down_revision: Union[str, None] = '004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create resume file type enum
    op.execute("CREATE TYPE resume_file_type AS ENUM ('pdf', 'docx', 'txt')")
    
    # Create resume parsing status enum
    op.execute("CREATE TYPE resume_parsing_status AS ENUM ('pending', 'success', 'failed')")
    
    # Create resumes table
    op.create_table(
        'resumes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('file_type', sa.Enum('pdf', 'docx', 'txt', name='resume_file_type'), nullable=False),
        sa.Column('extracted_text', sa.Text(), nullable=True),
        sa.Column('parsing_status', sa.Enum('pending', 'success', 'failed', name='resume_parsing_status'), nullable=False, server_default='pending'),
        sa.Column('parsing_error', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('storage_key', name='uq_resume_storage_key'),
    )
    
    # Create indexes
    op.create_index('ix_resumes_user_id', 'resumes', ['user_id'])
    op.create_index('ix_resumes_user_active', 'resumes', ['user_id', 'is_active'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_resumes_user_active', table_name='resumes')
    op.drop_index('ix_resumes_user_id', table_name='resumes')
    
    # Drop table
    op.drop_table('resumes')
    
    # Drop enums
    op.execute("DROP TYPE resume_parsing_status")
    op.execute("DROP TYPE resume_file_type")
