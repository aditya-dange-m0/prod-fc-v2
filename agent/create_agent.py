# """
# Full-Stack Development Agent Factory - FIXED for Prepared Statement Issue
# """

# import os
# import platform
# import asyncio
# import logging
# from typing import Optional
# from contextlib import asynccontextmanager

# # Windows fix
# if platform.system() == "Windows":
#     asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# from dotenv import load_dotenv
# from psycopg import AsyncConnection
# from psycopg.rows import dict_row
# from langchain.agents import create_agent
# from langchain_anthropic import ChatAnthropic
# from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
# from langgraph.store.postgres.aio import AsyncPostgresStore

# from agent.state import FullStackAgentState
# from context.runtime_context import RuntimeContext
# from agent.prompts import BASE_SYSTEM_PROMPT
# from agent.tools_loader import load_all_tools
# from middleware import (
#     MetadataExtractorMiddleware,
#     TokenTrackerMiddleware,
#     IterationTrackerMiddleware,
#     phase_aware_prompt,
# )


# load_dotenv()

# # Configure logging: DEBUG to file, INFO to console
# import os

# os.makedirs("log", exist_ok=True)

# # Root logger configuration
# root_logger = logging.getLogger()
# root_logger.setLevel(logging.DEBUG)  # Capture all levels

# # File handler - DEBUG level (captures everything)
# file_handler = logging.FileHandler("log/log_latest.log", mode="w", encoding="utf-8")
# file_handler.setLevel(logging.DEBUG)
# file_formatter = logging.Formatter(
#     "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
# )
# file_handler.setFormatter(file_formatter)

# # Console handler - INFO level (less verbose)
# console_handler = logging.StreamHandler()
# console_handler.setLevel(logging.INFO)
# console_formatter = logging.Formatter(
#     "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
# )
# console_handler.setFormatter(console_formatter)

# # Add handlers to root logger
# root_logger.addHandler(file_handler)
# root_logger.addHandler(console_handler)

# logger = logging.getLogger(__name__)


# def create_middleware_stack():
#     """Create middleware stack."""
#     return [
#         MetadataExtractorMiddleware(),
#         TokenTrackerMiddleware(),
#         IterationTrackerMiddleware(),
#         phase_aware_prompt,
#     ]


# @asynccontextmanager
# async def create_fullstack_agent(
#     model_name: str = "anthropic:claude-sonnet-4-5-20250929",
#     temperature: float = 0.1,
#     enable_checkpointer: bool = True,
#     enable_store: bool = True,
#     enable_middleware: bool = True,
#     debug: bool = True,
# ):
#     """
#     Create a full-stack development agent with proper prepared statement handling.

#     ✅ FIX: Uses prepare_threshold=None to disable prepared statements entirely
#     This prevents "DuplicatePreparedStatement" errors with connection pooling.
#     """
#     logger.info("=" * 80)
#     logger.info("🤖 Creating Full-Stack Development Agent (NEW API)")
#     logger.info("=" * 80)

#     # checkpointer = None
#     # store = None
#     # checkpoint_db_conn = None
#     # store_db_conn = None

#     # try:
#     #     # Load tools
#     #     logger.info("\n📦 Loading tools...")
#     #     tools = load_all_tools()
#     #     if len(tools) == 0:
#     #         raise RuntimeError("No tools loaded!")
#     #     logger.info(f"✅ Loaded {len(tools)} tools")

#     #     database_url = os.getenv("DATABASE_URL")
#     #     if database_url:
#     #         db_url = database_url.replace("postgresql+asyncpg://", "postgresql://")

#     #         # Setup Checkpointer with prepare_threshold=None
#     #         if enable_checkpointer:
#     #             logger.info("\n💾 Setting up checkpointer...")

#     #             # ✅ FIX: prepare_threshold=None fully disables prepared statements
#     #             # This prevents "prepared statement already exists" errors
#     #             checkpoint_db_conn = await AsyncConnection.connect(
#     #                 db_url,
#     #                 autocommit=True,
#     #                 prepare_threshold=None,  # ✅ None = disable completely (not 0!)
#     #                 row_factory=dict_row,
#     #             )

#     #             checkpointer = AsyncPostgresSaver(conn=checkpoint_db_conn)
#     #             await checkpointer.setup()
#     #             logger.info("✅ Checkpointer ready (prepared statements disabled)")

#     #         # Setup Store with prepare_threshold=None
#     #         if enable_store:
#     #             logger.info("\n🗄️ Setting up store...")

#     #             # ✅ FIX: Same for store connection
#     #             store_db_conn = await AsyncConnection.connect(
#     #                 db_url,
#     #                 autocommit=True,
#     #                 prepare_threshold=None,  # ✅ None = disable completely
#     #                 row_factory=dict_row,
#     #             )

#     #             store = AsyncPostgresStore(conn=store_db_conn)
#     #             await store.setup()
#     #             logger.info("✅ Store ready (prepared statements disabled)")
#     checkpointer = None
#     store = None

#     try:
#         # Load tools
#         logger.info("\n📦 Loading tools...")
#         tools = load_all_tools()
#         if len(tools) == 0:
#             raise RuntimeError("No tools loaded!")
#         logger.info(f"✅ Loaded {len(tools)} tools")

#         db_url = os.getenv("DIRECT_DATABASE_URL")
#         if db_url:
#             # Convert SQLAlchemy URL to psycopg format if needed
#             # db_url = database_url.replace("postgresql+asyncpg://", "postgresql://")

#             # # Setup Checkpointer
#             # if enable_checkpointer:
#             #     logger.info("\n💾 Setting up checkpointer...")

#             #     # ✅ Use from_conn_string (handles connection management)
#             #     checkpointer = await AsyncPostgresSaver.from_conn_string(
#             #         db_url,
#             #         pipeline=False,  # Set True for better performance with single connections
#             #     ).__aenter__()

#             #     # ✅ Create tables on first run
#             #     await checkpointer.setup()
#             #     logger.info("✅ Checkpointer ready")

#             # # Setup Store
#             # if enable_store:
#             #     logger.info("\n🗄️ Setting up store...")

#             #     # ✅ Use from_conn_string
#             #     store = await AsyncPostgresStore.from_conn_string(
#             #         db_url,
#             #         # Optional: Enable vector search
#             #         # index={
#             #         #     "dims": 1536,
#             #         #     "embed": "openai:text-embedding-3-small"
#             #         # }
#             #     ).__aenter__()

#             #     # ✅ Create tables on first run
#             #     await store.setup()
#             #     logger.info("✅ Store ready")
#             if enable_checkpointer:
#                 logger.info("\n💾 Setting up checkpointer...")

#                 checkpoint_conn = await AsyncConnection.connect(
#                     db_url,
#                     autocommit=True,
#                     prepare_threshold=None,
#                     row_factory=dict_row,
#                 )

#                 checkpointer = AsyncPostgresSaver(conn=checkpoint_conn)
#                 await checkpointer.setup()  # ✅ Safe even if tables exist
#                 logger.info("✅ Checkpointer ready")

#             # Setup Store
#             if enable_store:
#                 logger.info("\n🗄️ Setting up store...")

#                 store_conn = await AsyncConnection.connect(
#                     db_url,
#                     autocommit=True,
#                     prepare_threshold=None,
#                     row_factory=dict_row,
#                 )

#                 store = AsyncPostgresStore(conn=store_conn)
#                 await store.setup()  # ✅ Safe even if tables exist
#                 logger.info("✅ Store ready")
#         # Create Middleware
#         middleware = []
#         if enable_middleware:
#             logger.info("\n🔧 Creating middleware stack...")
#             middleware = create_middleware_stack()
#             logger.info(f"✅ Created {len(middleware)} middleware components")

#         # Create Agent
#         logger.info("\n🤖 Creating agent with NEW API...")
#         model = ChatAnthropic(
#             model="claude-sonnet-4-5-20250929",
#             temperature=temperature,
#             max_tokens=8192,  # ✅ Set max output tokens here!
#             timeout=60,
#             max_retries=2,
#         )
#         agent = create_agent(
#             model=model,
#             tools=tools,
#             system_prompt=BASE_SYSTEM_PROMPT,
#             middleware=middleware,
#             state_schema=FullStackAgentState,
#             context_schema=RuntimeContext,
#             checkpointer=checkpointer,
#             store=store,
#             interrupt_before=None,
#             interrupt_after=None,
#             debug=debug,
#             name="fullstack-agent",
#         )

#         logger.info("✅ Agent created successfully!")

#         # Summary
#         logger.info("\n" + "=" * 80)
#         logger.info("✅ Agent Ready!")
#         logger.info("=" * 80)
#         logger.info(f"Model: {model_name}")
#         logger.info(f"Tools: {len(tools)}")
#         logger.info(f"Middleware: {len(middleware)} components")
#         logger.info(f"Checkpointer: {'✅ Enabled' if checkpointer else '❌ Disabled'}")
#         logger.info(f"Store: {'✅ Enabled' if store else '❌ Disabled'}")
#         logger.info(f"Context Schema: RuntimeContext")
#         logger.info(f"Debug: {'✅ On' if debug else '❌ Off'}")
#         logger.info("=" * 80)

#         return agent

#     finally:
#         logger.info("\n🧹 Cleaning up agent resources...")

#         if checkpointer:
#             try:
#                 await checkpointer.conn.close()
#                 logger.info("✅ Checkpointer connection closed")
#             except Exception as e:
#                 logger.error(f"Error closing checkpointer connection: {e}")

#         if store:
#             try:
#                 await store.conn.close()
#                 logger.info("✅ Store connection closed")
#             except Exception as e:
#                 logger.error(f"Error closing store connection: {e}")

#         logger.info("✅ Cleanup complete")


"""
Full-Stack Development Agent Factory - WORKING VERSION
"""

import os
import platform
import asyncio
import logging
from typing import Optional
from contextlib import asynccontextmanager  # ✅ MUST import this!

# Windows fix
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from dotenv import load_dotenv
from psycopg import AsyncConnection
from psycopg.rows import dict_row
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

from agent.state import FullStackAgentState
from context.runtime_context import RuntimeContext
from agent.prompts import BASE_SYSTEM_PROMPT
from agent.tools_loader import load_all_tools
from middleware import (
    MetadataExtractorMiddleware,
    TokenTrackerMiddleware,
    IterationTrackerMiddleware,
    phase_aware_prompt,
)

load_dotenv()

# Configure logging
os.makedirs("log", exist_ok=True)
root_logger = logging.getLogger()
root_logger.setLevel(logging.DEBUG)

file_handler = logging.FileHandler("log/log_latest.log", mode="w", encoding="utf-8")
file_handler.setLevel(logging.DEBUG)
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(file_formatter)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
console_handler.setFormatter(console_formatter)

root_logger.addHandler(file_handler)
root_logger.addHandler(console_handler)

logger = logging.getLogger(__name__)


def create_middleware_stack():
    """Create middleware stack."""
    return [
        MetadataExtractorMiddleware(),
        TokenTrackerMiddleware(),
        IterationTrackerMiddleware(),
        phase_aware_prompt,
    ]


@asynccontextmanager  # ✅ Must be directly above the function, no blank lines!
async def create_fullstack_agent(
    model_name: str = "anthropic:claude-sonnet-4-5-20250929",
    temperature: float = 0.1,
    enable_checkpointer: bool = True,
    enable_store: bool = True,
    enable_middleware: bool = True,
    debug: bool = True,
):
    """
    Create a full-stack development agent with Supabase PostgreSQL persistence.

    Usage:
        async with create_fullstack_agent(debug=True) as agent:
            result = await agent.ainvoke(...)
    """
    logger.info("=" * 80)
    logger.info("🤖 Creating Full-Stack Development Agent (NEW API)")
    logger.info("=" * 80)

    checkpointer = None
    store = None
    checkpoint_conn = None
    store_conn = None

    try:
        # Load tools
        logger.info("\n📦 Loading tools...")
        tools = load_all_tools()
        if len(tools) == 0:
            raise RuntimeError("No tools loaded!")
        logger.info(f"✅ Loaded {len(tools)} tools")

        database_url = os.getenv("DATABASE_URL")
        if database_url:
            db_url = database_url

            # Use direct connection (port 5432) for Supabase
            if ":6543/" in db_url or ".pooler.supabase.com" in db_url:
                db_url = db_url.replace(":6543/", ":5432/")
                db_url = db_url.replace(".pooler.supabase.com", ".supabase.co")
                logger.info(
                    "🔧 Using DIRECT connection (port 5432) to bypass PgBouncer"
                )

            # Setup Checkpointer
            if enable_checkpointer:
                logger.info("\n💾 Setting up checkpointer...")

                checkpoint_conn = await AsyncConnection.connect(
                    db_url,
                    autocommit=True,
                    prepare_threshold=None,
                    row_factory=dict_row,
                )

                checkpointer = AsyncPostgresSaver(conn=checkpoint_conn)
                await checkpointer.setup()
                logger.info("✅ Checkpointer ready")

            # Setup Store
            if enable_store:
                logger.info("\n🗄️ Setting up store...")

                store_conn = await AsyncConnection.connect(
                    db_url,
                    autocommit=True,
                    prepare_threshold=None,
                    row_factory=dict_row,
                )

                store = AsyncPostgresStore(conn=store_conn)
                await store.setup()
                logger.info("✅ Store ready")

        # Create Middleware
        middleware = []
        if enable_middleware:
            logger.info("\n🔧 Creating middleware stack...")
            middleware = create_middleware_stack()
            logger.info(f"✅ Created {len(middleware)} middleware components")

        # Create Agent
        logger.info("\n🤖 Creating agent with NEW API...")
        model = ChatAnthropic(
            model="claude-sonnet-4-5-20250929",
            temperature=temperature,
            max_tokens=8192,
            timeout=60,
            max_retries=2,
        )
        agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=BASE_SYSTEM_PROMPT,
            middleware=middleware,
            state_schema=FullStackAgentState,
            context_schema=RuntimeContext,
            checkpointer=checkpointer,
            store=store,
            interrupt_before=None,
            interrupt_after=None,
            debug=debug,
            name="fullstack-agent",
        )

        logger.info("✅ Agent created successfully!")

        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("✅ Agent Ready!")
        logger.info("=" * 80)
        logger.info(f"Model: {model_name}")
        logger.info(f"Tools: {len(tools)}")
        logger.info(f"Middleware: {len(middleware)} components")
        logger.info(f"Checkpointer: {'✅ Enabled' if checkpointer else '❌ Disabled'}")
        logger.info(f"Store: {'✅ Enabled' if store else '❌ Disabled'}")
        logger.info(f"Context Schema: RuntimeContext")
        logger.info(f"Debug: {'✅ On' if debug else '❌ Off'}")
        logger.info("=" * 80)

        yield agent  # ✅ YIELD, not return!

    finally:
        logger.info("\n🧹 Cleaning up agent resources...")

        if checkpoint_conn:
            try:
                await checkpoint_conn.close()
                logger.info("✅ Checkpointer connection closed")
            except Exception as e:
                logger.error(f"Error closing checkpointer: {e}")

        if store_conn:
            try:
                await store_conn.close()
                logger.info("✅ Store connection closed")
            except Exception as e:
                logger.error(f"Error closing store: {e}")

        logger.info("✅ Cleanup complete")
