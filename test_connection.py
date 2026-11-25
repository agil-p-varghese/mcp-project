
import asyncio
from pathlib import Path
from fastmcp import Client


async def main():
    async with Client(Path("main.py")) as mcp_client:

        print("Connected to BakeHouse MCP Server!")

        test_cases = [
            {
                "name": "Unauthorized column",
                "sql": "SELECT password FROM bakery_sales;"
            },
            {
                "name": "Destructive operation",
                "sql": "DELETE FROM bakery_sales;"
            },
            {
                "name": "Multiple SQL statements",
                "sql": "SELECT * FROM bakery_sales; SELECT * FROM users;"
            },
            {
                "name": "Valid aggregation query",
                "sql": """
                    SELECT store_id,
                           SUM(product_store_sales_total) AS total_sales
                    FROM bakery_sales
                    GROUP BY store_id;
                """
            }
        ]

        for test in test_cases:
            print(f"\n========== {test['name']} ==========")

            result = await mcp_client.call_tool(
                "execute_readonly_sql",
                {"sql": test["sql"]}
            )

            print(result.structured_content)


if __name__ == "__main__":
    asyncio.run(main())
