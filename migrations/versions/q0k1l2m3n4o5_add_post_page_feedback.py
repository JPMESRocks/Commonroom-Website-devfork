"""Store anonymous feedback from the Posts page.

Revision ID: q0k1l2m3n4o5
Revises: p9j0k1l2m3n4
"""
from alembic import op
import sqlalchemy as sa

revision = 'q0k1l2m3n4o5'
down_revision = 'p9j0k1l2m3n4'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'post_page_feedback',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kind', sa.String(length=16), nullable=False),
        sa.Column('choice', sa.String(length=32), nullable=True),
        sa.Column('follow_up', sa.String(length=32), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_post_page_feedback_kind', 'post_page_feedback', ['kind'])
    op.create_index('ix_post_page_feedback_created_at', 'post_page_feedback', ['created_at'])


def downgrade():
    op.drop_table('post_page_feedback')
