"""Add verification retry tracking fields to cloud_accounts table

Revision ID: 002
Revises: 001
Create Date: 2024-12-21 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add verification_attempt_count and max_verification_attempts columns"""
    
    # Add verification_attempt_count column
    op.add_column(
        'cloud_accounts',
        sa.Column(
            'verification_attempt_count',
            sa.Integer(),
            nullable=False,
            server_default='0',
            comment='Number of verification attempts made'
        )
    )
    
    # Add max_verification_attempts column
    op.add_column(
        'cloud_accounts',
        sa.Column(
            'max_verification_attempts',
            sa.Integer(),
            nullable=False,
            server_default='5',
            comment='Maximum number of verification attempts allowed'
        )
    )


def downgrade() -> None:
    """Remove verification retry tracking fields"""
    
    # Drop max_verification_attempts column
    op.drop_column('cloud_accounts', 'max_verification_attempts')
    
    # Drop verification_attempt_count column
    op.drop_column('cloud_accounts', 'verification_attempt_count')
