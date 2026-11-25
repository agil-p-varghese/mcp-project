
import sqlglot
from sqlglot import exp
from pydantic import BaseModel, Field, field_validator


# Only this database table is currently approved.
ALLOWED_TABLES = {
    "bakery_sales"
}

# Approved columns from the bakery_sales table.
ALLOWED_COLUMNS = {
    "product_id",
    "product_weight",
    "product_sugar_content",
    "product_type",
    "product_mrp",
    "store_id",
    "store_establishment_year",
    "store_size",
    "store_location_city_type",
    "store_type",
    "product_store_sales_total"
}

# SQL operations that must never be executed.
FORBIDDEN_NODES = {
    "insert",
    "update",
    "delete",
    "merge",
    "create",
    "drop",
    "alter",
    "command",
    "transaction",
    "grant",
    "revoke"
}


class SQLQuery(BaseModel):
    sql: str = Field(min_length=1, max_length=10000)

    @field_validator("sql")
    @classmethod
    def validate_sql(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("SQL query cannot be empty.")

        # Parse using PostgreSQL dialect.
        try:
            statements = [
                stmt for stmt in sqlglot.parse(value, read="postgres")
                if stmt is not None
            ]
        except sqlglot.errors.ParseError as exc:
            raise ValueError(f"Invalid SQL syntax: {exc}") from exc

        # Reject multiple SQL statements.
        if len(statements) != 1:
            raise ValueError("Only one SQL statement is allowed.")

        statement = statements[0]

        # Only SELECT queries are permitted.
        # WITH queries are represented as SELECT expressions with CTEs.
        if not isinstance(statement, exp.Select):
            raise ValueError("Only SELECT/WITH queries are allowed.")

        # Reject write operations even if nested inside a CTE.
        for node in statement.walk():
            if node.key.lower() in FORBIDDEN_NODES:
                raise ValueError(
                    f"Forbidden SQL operation: {node.key}"
                )

        # Reject SELECT INTO and locking SELECT statements.
        if statement.args.get("into"):
            raise ValueError("SELECT INTO is not allowed.")

        if statement.args.get("locks") or statement.args.get("for"):
            raise ValueError("Locking queries are not allowed.")

        # Identify CTE names so they are not treated as database tables.
        cte_names = {
            cte.alias.lower()
            for cte in statement.find_all(exp.CTE)
            if cte.alias
        }

        # Validate actual database table references.
        referenced_tables = {
            table.name.lower()
            for table in statement.find_all(exp.Table)
            if table.name.lower() not in cte_names
        }

        if not referenced_tables:
            raise ValueError("Query must reference an approved database table.")

        invalid_tables = referenced_tables - ALLOWED_TABLES

        if invalid_tables:
            raise ValueError(
                f"Unauthorized tables: {invalid_tables}"
            )

        # Allow SQL aliases in addition to actual database columns.
        aliases = {
            alias.alias.lower()
            for alias in statement.find_all(exp.Alias)
            if alias.alias
        }

        # Validate referenced column names.
        for column in statement.find_all(exp.Column):

            column_name = column.name.lower()

            if column_name == "*":
                continue

            if (
                column_name not in ALLOWED_COLUMNS
                and column_name not in aliases
            ):
                raise ValueError(
                    f"Unauthorized column: {column_name}"
                )

        return value


def validate_sql_query(sql: str) -> str:
    validated = SQLQuery(sql=sql)
    return validated.sql
