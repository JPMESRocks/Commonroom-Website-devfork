"""Add daily wellbeing pulse responses."""
from alembic import op
import sqlalchemy as sa


revision = 'x7y8z9a0b1c2'
down_revision = 'w6x7y8z9a0b1'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'wellbeing_pulse_responses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('value', sa.Integer(), nullable=False),
        sa.Column('response_day', sa.String(10), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('visitor_token', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    op.create_index('ix_wellbeing_pulse_responses_response_day', 'wellbeing_pulse_responses', ['response_day'])
    op.create_index('ix_wellbeing_pulse_responses_user_id', 'wellbeing_pulse_responses', ['user_id'])
    op.create_index('ix_wellbeing_pulse_responses_visitor_token', 'wellbeing_pulse_responses', ['visitor_token'])
    op.create_index('ix_wellbeing_pulse_responses_created_at', 'wellbeing_pulse_responses', ['created_at'])


def downgrade():
    op.drop_table('wellbeing_pulse_responses')
