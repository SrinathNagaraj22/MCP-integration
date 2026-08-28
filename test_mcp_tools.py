import asyncio
from filesystem_mcp_server import server


async def main():

    print("======================================")
    print("       MCP TOOL FUNCTIONAL TEST")
    print("======================================")

    # -----------------------------------
    # 1. LIST FILES
    # -----------------------------------

    print("\n[1] Testing list_files()")

    result = await server.call_tool(
        "list_files",
        {}
    )

    print(result)

    # -----------------------------------
    # 2. SEARCH FILES
    # -----------------------------------

    print("\n[2] Testing search_files()")

    result = await server.call_tool(
        "search_files",
        {
            "query": ".pdf"
        }
    )

    print(result)

    # -----------------------------------
    # 3. READ RESOURCE
    # -----------------------------------

    print("\n[3] Testing filesystem resource")

    resource = await server.read_resource(
        "filesystem://resumes"
    )

    print(resource)

    # -----------------------------------
    # COMPLETE
    # -----------------------------------

    print("\n======================================")
    print("       MCP TOOL TEST COMPLETE")
    print("======================================")


if __name__ == "__main__":
    asyncio.run(main())