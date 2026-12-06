"""add email draft tables

Revision ID: f5bb7f0a962e
Revises: a0d7b23bf413
Create Date: 2026-12-06 09:59:34.719410

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'f5bb7f0a962e'
down_revision: Union[str, None] = 'a0d7b23bf413'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create generation status enum
    op.execute("CREATE TYPE draft_generation_status AS ENUM ('generated', 'edited', 'regenerated')")
    
    # Create email_drafts table
    op.create_table(
        'email_drafts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('contact_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('resume_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('email_address_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('subject', sa.String(length=500), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('purpose', sa.String(length=100), nullable=False),
        sa.Column('tone', sa.String(length=50), nullable=False),
        sa.Column('custom_instructions', sa.Text(), nullable=True),
        sa.Column('personalization_explanation', sa.JSON(), nullable=True),
        sa.Column('relevant_skills', sa.JSON(), nullable=True),
        sa.Column('evidence_used', sa.JSON(), nullable=True),
        sa.Column('ai_provider', sa.String(length=50), nullable=False),
        sa.Column('ai_model', sa.String(length=100), nullable=False),
        sa.Column('generation_status', sa.Enum('generated', 'edited', 'regenerated', name='draft_generation_status'), nullable=False, server_default='generated'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['contact_id'], ['contacts.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['resume_id'], ['resumes.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['email_address_id'], ['email_addresses.id'], ondelete='SET NULL'),
    )
    
    # Create indexes
    op.create_index('ix_email_drafts_user_id', 'email_drafts', ['user_id'])
    op.create_index('ix_email_drafts_user_created', 'email_drafts', ['user_id', 'created_at'])
    op.create_index('ix_email_drafts_company', 'email_drafts', ['company_id'])
    op.create_index('ix_email_drafts_contact', 'email_drafts', ['contact_id'])
    op.create_index('ix_email_drafts_resume_id', 'email_drafts', ['resume_id'])
    op.create_index('ix_email_drafts_email_address_id', 'email_drafts', ['email_address_id'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_email_drafts_email_address_id', table_name='email_drafts')
    op.drop_index('ix_email_drafts_resume_id', table_name='email_drafts')
    op.drop_index('ix_email_drafts_contact', table_name='email_drafts')
    op.drop_index('ix_email_drafts_company', table_name='email_drafts')
    op.drop_index('ix_email_drafts_user_created', table_name='email_drafts')
    op.drop_index('ix_email_drafts_user_id', table_name='email_drafts')
    
    # Drop table
    op.drop_table('email_drafts')
    
    # Drop enum
    op.execute("DROP TYPE draft_generation_status")
