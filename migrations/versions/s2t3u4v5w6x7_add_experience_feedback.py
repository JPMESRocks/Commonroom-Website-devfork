"""Store feedback from tag search, profiles, and chats.

Revision ID: s2t3u4v5w6x7
Revises: r1l2m3n4o5p6
"""
from alembic import op
import sqlalchemy as sa

revision = 's2t3u4v5w6x7'
down_revision = 'r1l2m3n4o5p6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'experience_feedback',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('context', sa.String(length=32), nullable=False),
        sa.Column('choice', sa.String(length=48), nullable=False),
        sa.Column('follow_up', sa.String(length=48), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_experience_feedback_context', 'experience_feedback', ['context'])
    op.create_index('ix_experience_feedback_created_at', 'experience_feedback', ['created_at'])


def downgrade():
    op.drop_table('experience_feedback')
