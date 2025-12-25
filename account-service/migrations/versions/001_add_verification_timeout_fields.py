"""Add verification timeout tracking fields to cloud_accounts table

Revision ID: 001
Revises: 
Create Date: 2024-12-21 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add onboarding_initiated_at and verification_timeout_status columns"""
    
    # Add onboarding_initiated_at column
    op.add_column(
        'cloud_accounts',
        sa.Column(
            'onboarding_initiated_at',
            sa.DateTime(),
            nullable=True,
            comment='Timestamp when onboarding was initiated (for timeout tracking)'
        )
    )
    
    # Add verification_timeout_status column
    op.add_column(
        'cloud_accounts',
        sa.Column(
            'verification_timeout_status',
            sa.String(length=50),
            nullable=True,
            comment="Status of verification timeout: 'pending', 'expired', 'completed'"
        )
    )


def downgrade() -> None:
    """Remove verification timeout tracking fields"""
    
    # Drop verification_timeout_status column
    op.drop_column('cloud_accounts', 'verification_timeout_status')
    
    # Drop onboarding_initiated_at column
    op.drop_column('cloud_accounts', 'onboarding_initiated_at')
