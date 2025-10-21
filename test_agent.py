# """
# test_agent.py - CORRECTED VERSION
# """

# import asyncio
# import platform
# import logging

# # Windows fix - MUST be at the top
# if platform.system() == "Windows":
#     asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# from agent import create_fullstack_agent, FullStackAgentState
# from context.runtime_context import RuntimeContext

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)


# async def main():
#     """Test agent with proper async context manager usage."""

#     logger.info("🧪 Testing agent...")

#     user_id = "test_adi_01"
#     project_id = "test_project_adi_01"

#     # ✅ CREATE RUNTIME CONTEXT
#     context = RuntimeContext(
#         user_id=user_id,
#         project_id=project_id,
#         project_name="Test Todo App",
#     )
#     # ✅ CORRECTED: Use async with for context manager
#     async with create_fullstack_agent(debug=True) as agent:

#         # Create state
#         # state = FullStackAgentState(
#         #     "messages":[
#         #         {
#         #             "role": "user",
#         #             "content": "we want to test write tools can u write a simple python file using write tool.[imp : only test write file tool]",
#         #         }
#         #     ]
#         # )

#         # # Config with thread_id
#         # config = {
#         #     "configurable": {
#         #         "thread_id": project_id,
#         #     },
#         # }

#         # Invoke agent
#         logger.info("\n💬 Invoking agent...")
#         logger.info(f"Thread ID: {project_id}")
#         logger.info(f"Context: {context.get_summary()}")

#         result = await agent.ainvoke(
#             {
#                 "messages": [
#                     {
#                         "role": "user",
#                         "content": "Now, we want to test File tools one by one Like read_file,write_file,file_exists,list_directory,create_directory,delete_file,batch_read_files,batch_write_files only test files not token heavy files Simple fast api server files with two routes health and test route. One tool at a time. and I have created code directory in home/users/code Create backend test folder in code create test files in it[IMP : Test files only include fastapi backend setup files]",
#                     }
#                 ],
#                 "user_id": "1",
#                 "project_id": "2",
#             },
#             {"configurable": {"thread_id": "1"}},
#             context=context,
#             stream_mode="checkpoints",
#             print_mode="checkpoints",
#         )

#         # result = await agent.ainvoke(state, config=config, context=context)

#         # Print response
#         logger.info("\n" + "=" * 80)
#         logger.info("🤖 Agent Response:")
#         logger.info("=" * 80)
#         logger.info("\n✅ Test complete!")

#         # Cleanup happens automatically when exiting the async with block


# if __name__ == "__main__":
#     asyncio.run(main())


"""Test the full-stack agent"""
import asyncio
import logging
from agent.create_agent import create_fullstack_agent
from context.runtime_context import RuntimeContext
from agent import FullStackAgentState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    logger.info("🧪 Testing agent...")
    user_id = "test_adi_01"
    project_id = "test_project_adi_01"
    # ✅ Use async with
    async with create_fullstack_agent(debug=True) as agent:

        # Test basic invocation
        config = {"configurable": {"thread_id": "test-123"}}
        context = RuntimeContext(
            user_id=user_id,
            project_id=project_id,
            project_name="Test Todo App",
        )
        result = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Now, we want to test File tools one by one Like read_file,write_file,file_exists,list_directory,create_directory,delete_file,batch_read_files,batch_write_files only test files not token heavy files Simple fast api server files with two routes health and test route. One tool at a time. and I have created code directory in home/users/code Create backend test folder in code create test files in it[IMP : Test files only include fastapi backend setup files]",
                    }
                ],
                "user_id": "1",
                "project_id": "2",
            },
            config=config,
            context=context,
        )

        logger.info("\n" + "=" * 80)
        logger.info("✅ RESULT:")
        logger.info("=" * 80)
        logger.info(str(result))

        # Test checkpoint persistence
        logger.info("\n" + "=" * 80)
        logger.info("Testing checkpoint persistence...")
        logger.info("=" * 80)

        # Get state
        state = await agent.aget_state(config)
        logger.info(
            f"\n✅ State retrieved: {len(state.values.get('messages', []))} messages"
        )

    logger.info("\n🎉 Test complete!")


if __name__ == "__main__":
    asyncio.run(main())
