"""
Concrete connector implementations for common data sources.

Provides ready-to-use connectors for:
- Databases: PostgreSQL, MySQL, SQLite
- APIs: REST, GraphQL
- LLMs: OpenAI, Anthropic Claude

Each connector is a concrete morphism implementation that can be
composed with other morphisms using the >> operator.

Examples:
    >>> from quiver.connectors import PostgresDB, RestAPI, OpenAIChat
    >>>
    >>> # Create connectors
    >>> db = PostgresDB("postgresql://localhost/mydb")
    >>> api = RestAPI("https://api.example.com")
    >>> llm = OpenAIChat(api_key=os.getenv("OPENAI_API_KEY"))
    >>>
    >>> # Create morphisms using connectors
    >>> fetch_user = db.query("SELECT * FROM users WHERE id = %(id)s")
    >>> enrich_user = api.get("/enrich/user/{user_id}")
    >>> summarize = llm.chat("Summarize this user profile: {profile}")
    >>>
    >>> # Compose them
    >>> pipeline = fetch_user >> enrich_user >> summarize
    >>> result = execute(pipeline, {"id": 123})
"""

from .openai import OpenAI, OpenAIChat, OpenAICompletion, OpenAIEmbedding, OpenAIError
from .postgres import PostgresDB, PostgresError, PostgresQuery
from .rest import RestAPI, RestDelete, RestGet, RestPost, RestPut

__all__ = [
    # PostgreSQL
    "PostgresDB",
    "PostgresQuery",
    "PostgresError",
    # REST API
    "RestAPI",
    "RestGet",
    "RestPost",
    "RestPut",
    "RestDelete",
    # OpenAI
    "OpenAI",
    "OpenAIChat",
    "OpenAICompletion",
    "OpenAIEmbedding",
    "OpenAIError",
]
