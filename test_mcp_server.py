import asyncio

from filesystem_mcp_server import server


async def main():

    print("MCP filesystem server imported successfully")

    # -----------------------------
    # LIST TOOLS
    # -----------------------------
    tools = await server.list_tools()

    print("\nTools:")
    for tool in tools:
        print(f" - {tool.name}")

    # -----------------------------
    # LIST RESOURCES
    # -----------------------------
    resources = await server.list_resources()

    print("\nResources:")
    for resource in resources:
        print(f" - {resource.uri}")

    print("\nMCP server test completed successfully.")


if __name__ == "__main__":
    asyncio.run(main())