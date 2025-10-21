"""
LangChain database setup script - Windows compatible.

Fixes Windows ProactorEventLoop issue with psycopg.
"""

import asyncio
import os
import sys
import platform
import logging
from dotenv import load_dotenv

# ===================================================================
# WINDOWS FIX: Set correct event loop policy BEFORE any imports
# ===================================================================
if platform.system() == 'Windows':
    # Use SelectorEventLoop on Windows (required for psycopg)
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Now safe to import LangChain
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

# Export db_manager functions for use in service.py
from db.db_manager import get_db_session, init_db, close_db

load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)
logger = logging.getLogger(__name__)


async def setup_langchain_tables():
    """
    Initialize LangChain/LangGraph tables in Supabase.
    
    Creates:
    - checkpoints, checkpoint_blobs, checkpoint_writes (chat history)
    - store (long-term memory)
    """
    
    # Get database URL
    database_url = os.getenv("DIRECT_DATABASE_URL")
    
    if not database_url:
        logger.error("❌ DIRECT_DATABASE_URL not found in .env file")
        return False
    
    # Clean URL (LangChain setup needs plain postgresql://)
    if "postgresql+asyncpg://" in database_url:
        database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    
    logger.info("=" * 80)
    logger.info("🔧 LangChain Database Setup")
    logger.info("=" * 80)
    
    # Show OS info
    logger.info(f"💻 Platform: {platform.system()} {platform.release()}")
    logger.info(f"🐍 Python: {sys.version.split()[0]}")
    logger.info(f"📍 Database: {database_url.split('@')[1].split('/')[0] if '@' in database_url else 'hidden'}")
    logger.info("")
    
    try:
        # =====================================================================
        # SETUP 1: Checkpointer Tables (Chat History)
        # =====================================================================
        
        logger.info("📊 Step 1/2: Creating checkpointer tables...")
        
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            await checkpointer.setup()
        
        logger.info("✅ Checkpointer tables created:")
        logger.info("   • checkpoints")
        logger.info("   • checkpoint_blobs")
        logger.info("   • checkpoint_writes")
        logger.info("")
        
        # =====================================================================
        # SETUP 2: Store Tables (Long-term Memory)
        # =====================================================================
        
        logger.info("📊 Step 2/2: Creating store tables...")
        
        async with AsyncPostgresStore.from_conn_string(database_url) as store:
            await store.setup()
        
        logger.info("✅ Store tables created:")
        logger.info("   • store")
        logger.info("")
        
        # =====================================================================
        # SUCCESS SUMMARY
        # =====================================================================
        
        logger.info("=" * 80)
        logger.info("🎉 SUCCESS! LangChain database setup complete!")
        logger.info("=" * 80)
        logger.info("")
        logger.info("Your database now has:")
        logger.info("")
        logger.info("📦 Application Tables:")
        logger.info("   • users")
        logger.info("   • projects")
        logger.info("   • project_files")
        logger.info("   • project_snapshots")
        logger.info("   • project_thoughts")
        logger.info("")
        logger.info("🤖 LangChain Tables:")
        logger.info("   • checkpoints         → Chat history & state")
        logger.info("   • checkpoint_blobs    → Large data")
        logger.info("   • checkpoint_writes   → State updates")
        logger.info("   • store              → Long-term memory")
        logger.info("")
        logger.info("✅ Ready to run your agent!")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ Setup failed!")
        logger.error("=" * 80)
        logger.error(f"Error: {e}")
        logger.error("")
        logger.error("Common issues:")
        logger.error("1. Check DIRECT_DATABASE_URL in .env")
        logger.error("2. Verify database credentials")
        logger.error("3. Ensure database is accessible")
        logger.error("4. Check firewall/network settings")
        logger.error("=" * 80)
        return False


async def verify_setup():
    """Verify LangChain tables exist"""
    
    database_url = os.getenv("DIRECT_DATABASE_URL", "")
    
    if "postgresql+asyncpg://" in database_url:
        database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    
    logger.info("=" * 80)
    logger.info("🔍 Verifying LangChain Setup")
    logger.info("=" * 80)
    logger.info("")
    
    try:
        # Test checkpointer
        logger.info("Checking checkpointer tables...")
        async with AsyncPostgresSaver.from_conn_string(database_url) as checkpointer:
            logger.info("✅ Checkpointer tables OK")
        
        # Test store
        logger.info("Checking store tables...")
        async with AsyncPostgresStore.from_conn_string(database_url) as store:
            logger.info("✅ Store tables OK")
        
        logger.info("")
        logger.info("=" * 80)
        logger.info("✅ All LangChain tables verified!")
        logger.info("=" * 80)
        
        return True
        
    except Exception as e:
        logger.error("")
        logger.error("=" * 80)
        logger.error("❌ Verification failed!")
        logger.error("=" * 80)
        logger.error(f"Error: {e}")
        logger.error("")
        logger.error("💡 Run setup first: python setup_langchain_db.py")
        logger.error("=" * 80)
        return False


def main():
    """Main entry point with proper event loop handling"""
    
    # Parse command
    verify_mode = len(sys.argv) > 1 and sys.argv[1] == "verify"
    
    # Run async function
    if verify_mode:
        success = asyncio.run(verify_setup())
    else:
        success = asyncio.run(setup_langchain_tables())
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
