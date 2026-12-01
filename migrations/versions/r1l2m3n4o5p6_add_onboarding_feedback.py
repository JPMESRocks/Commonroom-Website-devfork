"""Store anonymous onboarding feedback.

Revision ID: r1l2m3n4o5p6
Revises: q0k1l2m3n4o5
"""
from alembic import op
import sqlalchemy as sa

revision = 'r1l2m3n4o5p6'
down_revision = 'q0k1l2m3n4o5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'onboarding_feedback',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('choice', sa.String(length=32), nullable=False),
        sa.Column('detail', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_onboarding_feedback_choice', 'onboarding_feedback', ['choice'])
    op.create_index('ix_onboarding_feedback_created_at', 'onboarding_feedback', ['created_at'])


def downgrade():
    op.drop_table('onboarding_feedback')
