"""Vector database nodes for embeddings and similarity search."""

import numpy as np
from typing import List, Tuple, Dict, Any
from quiver.nodebook import Node, Schema, Input, Output, NodeType, node


# In-memory vector store (simple but functional)
_VECTOR_STORES: Dict[str, Dict[str, Any]] = {}


@node("CreateVectorStore")
class CreateVectorStore(Node):
    """Create a new in-memory vector store."""

    schema = Schema(
        display_name="Create Vector Store",
        category="vectordb",
        description="Create a new vector database for storing embeddings",
        inputs=[
            Input.String("store_name", default="default", tooltip="Name of the vector store"),
        ],
        outputs=[
            Output("store_name", NodeType.STRING, tooltip="Name of created store")
        ],
        effects=["pure"],  # Creating the name is pure, storage happens in Store node
        cost=0.0,
        latency=1.0
    )

    def execute(self, store_name):
        """Create or get existing store."""
        if store_name not in _VECTOR_STORES:
            _VECTOR_STORES[store_name] = {
                "vectors": [],
                "metadata": [],
                "ids": []
            }
        return (store_name,)


@node("StoreEmbedding")
class StoreEmbedding(Node):
    """Store an embedding vector with metadata."""

    schema = Schema(
        display_name="Store Embedding",
        category="vectordb",
        description="Store a vector embedding with associated metadata",
        inputs=[
            Input.String("store_name", default="default", tooltip="Vector store name"),
            Input.String("doc_id", default="", tooltip="Document ID"),
            Input(name="embedding", type=NodeType.LIST, label="Embedding", default=[], tooltip="Embedding vector"),
            Input.String("text", default="", tooltip="Original text"),
            Input(name="metadata", type=NodeType.DICT, label="Metadata", default={}, tooltip="Additional metadata")
        ],
        outputs=[
            Output("success", NodeType.BOOLEAN, tooltip="True if stored successfully")
        ],
        effects=["state"],  # Modifies global state
        cost=0.0,
        latency=10.0
    )

    def execute(self, store_name, doc_id, embedding, text, metadata):
        """Store embedding in vector store."""
        if store_name not in _VECTOR_STORES:
            return (False,)

        store = _VECTOR_STORES[store_name]

        # Add to store
        store["vectors"].append(embedding)
        store["ids"].append(doc_id)
        store["metadata"].append({
            "text": text,
            **metadata
        })

        return (True,)


@node("SearchSimilar")
class SearchSimilar(Node):
    """Search for similar vectors using cosine similarity."""

    schema = Schema(
        display_name="Search Similar",
        category="vectordb",
        description="Find the most similar documents to a query embedding",
        inputs=[
            Input.String("store_name", default="default", tooltip="Vector store name"),
            Input(name="query_embedding", type=NodeType.LIST, label="Query Embedding", default=[], tooltip="Query vector"),
            Input.Int("top_k", default=3, tooltip="Number of results to return")
        ],
        outputs=[
            Output("results", NodeType.LIST, tooltip="List of similar documents with scores")
        ],
        effects=["pure"],  # Search is deterministic given store state
        cost=0.0,
        latency=50.0
    )

    def execute(self, store_name, query_embedding, top_k):
        """Search for similar vectors."""
        if store_name not in _VECTOR_STORES:
            return ([],)

        store = _VECTOR_STORES[store_name]

        if not store["vectors"]:
            return ([],)

        # Convert to numpy arrays
        query_vec = np.array(query_embedding)
        vectors = np.array(store["vectors"])

        # Compute cosine similarity
        # cosine_sim = dot(A, B) / (||A|| * ||B||)
        norms = np.linalg.norm(vectors, axis=1)
        query_norm = np.linalg.norm(query_vec)

        if query_norm == 0:
            return ([],)

        similarities = np.dot(vectors, query_vec) / (norms * query_norm + 1e-10)

        # Get top_k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]

        # Build results
        results = []
        for idx in top_indices:
            results.append({
                "id": store["ids"][int(idx)],
                "score": float(similarities[int(idx)]),
                "text": store["metadata"][int(idx)].get("text", ""),
                "metadata": store["metadata"][int(idx)]
            })

        return (results,)


@node("ExtractSearchResults")
class ExtractSearchResults(Node):
    """Extract text from search results for RAG."""

    schema = Schema(
        display_name="Extract Search Results",
        category="vectordb",
        description="Extract text content from search results for context injection",
        inputs=[
            Input(name="results", type=NodeType.LIST, label="Results", default=[], tooltip="Search results"),
        ],
        outputs=[
            Output("context", NodeType.STRING, tooltip="Combined text from all results")
        ],
        effects=["pure"],
        cost=0.0,
        latency=5.0
    )

    def execute(self, results):
        """Extract and combine text from results."""
        if not results:
            return ("",)

        texts = []
        for i, result in enumerate(results, 1):
            text = result.get("text", "")
            score = result.get("score", 0.0)
            texts.append(f"[Document {i}] (score: {score:.3f})\n{text}")

        return ("\n\n---\n\n".join(texts),)


@node("GetStoreStats")
class GetStoreStats(Node):
    """Get statistics about a vector store."""

    schema = Schema(
        display_name="Vector Store Stats",
        category="vectordb",
        description="Get information about a vector store",
        inputs=[
            Input.String("store_name", default="default", tooltip="Vector store name"),
        ],
        outputs=[
            Output("count", NodeType.INT, tooltip="Number of vectors stored"),
            Output("dimension", NodeType.INT, tooltip="Embedding dimension")
        ],
        effects=["pure"],
        cost=0.0,
        latency=5.0
    )

    def execute(self, store_name):
        """Get store statistics."""
        if store_name not in _VECTOR_STORES:
            return (0, 0)

        store = _VECTOR_STORES[store_name]
        count = len(store["vectors"])
        dimension = len(store["vectors"][0]) if count > 0 else 0

        return (count, dimension)
