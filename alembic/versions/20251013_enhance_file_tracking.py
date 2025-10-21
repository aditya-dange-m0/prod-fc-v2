"""Enhance file tracking with deletion and metadata support

Revision ID: 20251013_enhance_file_tracking
Revises: d41e14fbc9d4
Create Date: 2025-10-13 22:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251013_enhance_file_tracking'
down_revision = 'd41e14fbc9d4'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns to file_versions table
    op.add_column('file_versions', sa.Column('mime_type', sa.String(100), nullable=True))
    op.add_column('file_versions', sa.Column('file_hash', sa.String(64), nullable=True))
    op.add_column('file_versions', sa.Column('modified_time', sa.DateTime(), nullable=True))
    
    # Deletion tracking columns
    op.add_column('file_versions', sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('file_versions', sa.Column('deleted_at', sa.DateTime(), nullable=True))
    op.add_column('file_versions', sa.Column('deleted_by_tool', sa.String(100), nullable=True))
    
    # Operation tracking
    op.add_column('file_versions', sa.Column('operation_type', sa.String(50), nullable=False, server_default='create'))
    
    # Create new indexes for enhanced functionality
    op.create_index('ix_file_versions_deleted', 'file_versions', ['project_id', 'is_deleted', 'deleted_at'])
    op.create_index('ix_file_versions_operation', 'file_versions', ['project_id', 'operation_type', 'created_at'])


def downgrade():
    # Drop indexes
    op.drop_index('ix_file_versions_operation', table_name='file_versions')
    op.drop_index('ix_file_versions_deleted', table_name='file_versions')
    
    # Drop new columns
    op.drop_column('file_versions', 'operation_type')
    op.drop_column('file_versions', 'deleted_by_tool')
    op.drop_column('file_versions', 'deleted_at')
    op.drop_column('file_versions', 'is_deleted')
    op.drop_column('file_versions', 'modified_time')
    op.drop_column('file_versions', 'file_hash')
    op.drop_column('file_versions', 'mime_type')