"""add_email_discovery_tables

Revision ID: 004
Revises: 003
Create Date: 2024-12-01 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision: str = '004'
down_revision: Union[str, None] = '003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create email_type_enum
    op.execute("""
        CREATE TYPE email_type_enum AS ENUM (
            'business',
            'generic_business',
            'personal',
            'unknown'
        )
    """)
    
    # Create email_verification_status_enum
    op.execute("""
        CREATE TYPE email_verification_status_enum AS ENUM (
            'discovered',
            'syntax_valid',
            'domain_valid',
            'publicly_published',
            'unverified',
            'invalid',
            'verification_failed'
        )
    """)
    
    # Create email_addresses table
    op.create_table(
        'email_addresses',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('normalized_email', sa.String(length=255), nullable=False),
        sa.Column('email_type', sa.Enum(
            'business',
            'generic_business',
            'personal',
            'unknown',
            name='email_type_enum'
        ), nullable=False, server_default='unknown'),
        sa.Column('verification_status', sa.Enum(
            'discovered',
            'syntax_valid',
            'domain_valid',
            'publicly_published',
            'unverified',
            'invalid',
            'verification_failed',
            name='email_verification_status_enum'
        ), nullable=False, server_default='discovered'),
        sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('contact_id', UUID(as_uuid=True), nullable=True),
        sa.Column('company_id', UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['contact_id'], ['contacts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('normalized_email', 'user_id', name='uq_email_user'),
    )
    
    # Create indexes
    op.create_index('ix_email_addresses_email', 'email_addresses', ['email'])
    op.create_index('ix_email_addresses_normalized_email', 'email_addresses', ['normalized_email'])
    op.create_index('ix_email_addresses_contact_id', 'email_addresses', ['contact_id'])
    op.create_index('ix_email_addresses_company_id', 'email_addresses', ['company_id'])
    op.create_index('ix_email_addresses_user_id', 'email_addresses', ['user_id'])
    op.create_index('ix_email_contact', 'email_addresses', ['contact_id'])
    op.create_index('ix_email_company', 'email_addresses', ['company_id'])
    
    # Create email_sources table
    op.create_table(
        'email_sources',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('email_address_id', UUID(as_uuid=True), nullable=False),
        sa.Column('source_type', sa.String(length=100), nullable=False),
        sa.Column('source_url', sa.String(length=1000), nullable=False),
        sa.Column('source_title', sa.String(length=500), nullable=True),
        sa.Column('evidence_text', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('retrieved_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['email_address_id'], ['email_addresses.id'], ondelete='CASCADE'),
    )
    
    # Create indexes
    op.create_index('ix_email_sources_email_address_id', 'email_sources', ['email_address_id'])
    op.create_index('ix_email_sources_source_type', 'email_sources', ['source_type'])


def downgrade() -> None:
    # Drop tables
    op.drop_table('email_sources')
    op.drop_table('email_addresses')
    
    # Drop enums
    op.execute('DROP TYPE email_verification_status_enum')
    op.execute('DROP TYPE email_type_enum')
