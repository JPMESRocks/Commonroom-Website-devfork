"""Record whether onboarding respondents already have a profile.

Revision ID: t3u4v5w6x7y8
Revises: s2t3u4v5w6x7
"""
from alembic import op
import sqlalchemy as sa

revision = 't3u4v5w6x7y8'
down_revision = 's2t3u4v5w6x7'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('onboarding_feedback') as batch_op:
        batch_op.add_column(sa.Column('profile_status', sa.String(length=8), nullable=True))


def downgrade():
    with op.batch_alter_table('onboarding_feedback') as batch_op:
        batch_op.drop_column('profile_status')
