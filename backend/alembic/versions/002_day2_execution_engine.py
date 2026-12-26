"""add day2 execution engine columns and task_history

Revision ID: 002_day2_execution_engine
Revises: 001_create_tasks_table
Create Date: 2026-12-26 14:20:00.000000
"""

import sqlalchemy as sa
from alembic import op

revision = "002_day2_execution_engine"
down_revision = "001_create_tasks_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    execution_status_enum = sa.Enum(
        "IDLE",
        "PLANNING",
        "EXECUTING",
        "AWAITING_APPROVAL",
        "COMPLETED",
        "FAILED",
        name="execution_status",
    )
    execution_status_enum.create(op.get_bind(), checkfirst=True)

    op.add_column("tasks", sa.Column("parent_task_id", sa.String(length=36), nullable=True))
    op.add_column(
        "tasks",
        sa.Column("urgency_score", sa.Integer(), nullable=False, server_default="5"),
    )
    op.add_column(
        "tasks",
        sa.Column("importance_score", sa.Integer(), nullable=False, server_default="5"),
    )
    op.add_column(
        "tasks",
        sa.Column("priority_score", sa.Float(), nullable=False, server_default="5.0"),
    )
    op.add_column(
        "tasks",
        sa.Column(
            "execution_status",
            execution_status_enum,
            nullable=False,
            server_default="IDLE",
        ),
    )
    op.add_column(
        "tasks",
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_tasks_parent_task_id", "tasks", ["parent_task_id"])
    op.create_foreign_key(
        "fk_tasks_parent_task_id",
        "tasks",
        "tasks",
        ["parent_task_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.create_table(
        "task_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "task_id",
            sa.String(length=36),
            sa.ForeignKey("tasks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("execution_status", execution_status_enum, nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_task_history_task_id", "task_history", ["task_id"])


def downgrade() -> None:
    op.drop_index("ix_task_history_task_id", table_name="task_history")
    op.drop_table("task_history")
    op.drop_constraint("fk_tasks_parent_task_id", "tasks", type_="foreignkey")
    op.drop_index("ix_tasks_parent_task_id", table_name="tasks")
    op.drop_column("tasks", "progress")
    op.drop_column("tasks", "execution_status")
    op.drop_column("tasks", "priority_score")
    op.drop_column("tasks", "importance_score")
    op.drop_column("tasks", "urgency_score")
    op.drop_column("tasks", "parent_task_id")
