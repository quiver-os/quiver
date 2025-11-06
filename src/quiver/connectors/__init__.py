"""
Concrete connector implementations for common data sources.

Provides ready-to-use connectors for:
- Databases: PostgreSQL, Neo4j
- APIs: REST, GraphQL
- LLMs: OpenAI, Anthropic Claude

Each connector is a concrete morphism implementation that can be
composed with other morphisms using the >> operator.

Examples:
    >>> from quiver.connectors import PostgresDB, Neo4jDB, RestAPI, OpenAIChat
    >>>
    >>> # Create connectors
    >>> db = PostgresDB("postgresql://localhost/mydb")
    >>> graph = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))
    >>> api = RestAPI("https://api.example.com")
    >>> llm = OpenAIChat(api_key=os.getenv("OPENAI_API_KEY"))
    >>>
    >>> # Create morphisms using connectors
    >>> fetch_user = db.query("SELECT * FROM users WHERE id = %(id)s")
    >>> fetch_graph = graph.query("MATCH (n:User {id: $id}) RETURN n")
    >>> enrich_user = api.get("/enrich/user/{user_id}")
    >>> summarize = llm.chat("Summarize this user profile: {profile}")
    >>>
    >>> # Compose them
    >>> pipeline = fetch_user >> enrich_user >> summarize
    >>> result = execute(pipeline, {"id": 123})
"""

from .neo4j import Neo4jDB, Neo4jError, Neo4jQuery
from .openai import OpenAI, OpenAIChat, OpenAICompletion, OpenAIEmbedding, OpenAIError
from .postgres import PostgresDB, PostgresError, PostgresQuery
from .rest import RestAPI, RestDelete, RestGet, RestPost, RestPut

__all__ = [
    # PostgreSQL
    "PostgresDB",
    "PostgresQuery",
    "PostgresError",
    # Neo4j
    "Neo4jDB",
    "Neo4jQuery",
    "Neo4jError",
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
