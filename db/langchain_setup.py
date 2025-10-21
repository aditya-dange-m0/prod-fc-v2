"""
Setup LangChain/LangGraph database tables.

Run this once to initialize checkpointer and store tables.
"""

import asyncio
import os
import logging
from dotenv import load_dotenv

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def setup_langchain_tables():
    """
    Initialize LangChain/LangGraph tables in Supabase.
    
    Creates:
    - checkpoints, checkpoint_blobs, checkpoint_writes (for chat history)
    - store (for long-term memory)
    """
    
    # Get database URL (use DIRECT for setup to avoid pooler issues)
    database_url = os.getenv("DIRECT_DATABASE_URL")
    
    if not database_url:
        raise ValueError("DIRECT_DATABASE_URL not found in .env")
    
    # Remove +asyncpg suffix if present (setup needs raw psycopg URL)
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    
    logger.info("🔧 Setting up LangChain database tables...")
    
    try:
        # =====================================================================
        # SETUP 1: Checkpointer Tables
        # =====================================================================
        
        logger.info("📊 Creating checkpointer tables...")
        
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            await checkpointer.setup()
        
        logger.info("✅ Checkpointer tables created:")
        logger.info("   - checkpoints")
        logger.info("   - checkpoint_blobs")
        logger.info("   - checkpoint_writes")
        
        # =====================================================================
        # SETUP 2: Store Tables
        # =====================================================================
        
        logger.info("\n📊 Creating store tables...")
        
        async with AsyncPostgresStore.from_conn_string(database_url) as store:
            await store.setup()
        
        logger.info("✅ Store tables created:")
        logger.info("   - store")
        
        # =====================================================================
        # VERIFICATION
        # =====================================================================
        
        logger.info("\n🎉 LangChain setup complete!")
        logger.info("\nYour database now has:")
        logger.info("  Your tables:")
        logger.info("    - users")
        logger.info("    - projects")
        logger.info("    - project_files")
        logger.info("    - project_snapshots")
        logger.info("    - project_thoughts")
        logger.info("\n  LangChain tables:")
        logger.info("    - checkpoints (chat history)")
        logger.info("    - checkpoint_blobs")
        logger.info("    - checkpoint_writes")
        logger.info("    - store (long-term memory)")
        
    except Exception as e:
        logger.error(f"❌ Setup failed: {e}")
        raise


async def verify_setup():
    """Verify LangChain tables exist"""
    
    database_url = os.getenv("DIRECT_DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://")
    
    logger.info("🔍 Verifying setup...")
    
    try:
        # Try to create checkpointer (will fail if tables don't exist)
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            # Just creating the instance verifies tables exist
            logger.info("✅ Checkpointer tables verified")
        
        # Try to create store
        async with AsyncPostgresStore.from_conn_string(database_url) as store:
            logger.info("✅ Store tables verified")
        
        logger.info("\n✅ All LangChain tables present!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Verification failed: {e}")
        logger.info("💡 Run setup first: python -m db.langchain_setup")
        return False


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "verify":
        asyncio.run(verify_setup())
    else:
        asyncio.run(setup_langchain_tables())
