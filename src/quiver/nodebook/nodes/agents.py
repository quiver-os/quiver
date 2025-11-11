"""Agent and LLM nodes for conversational AI."""

import os
from typing import Dict, Any, List
from quiver.nodebook import Node, Schema, Input, Output, NodeType, node

# Store agent conversation states keyed by node execution ID
_AGENT_STATES: Dict[str, Any] = {}


@node("TextEmbedding")
class TextEmbedding(Node):
    """Generate OpenAI embedding for text."""

    schema = Schema(
        display_name="Text Embedding",
        category="agents",
        description="Generate vector embedding using OpenAI API",
        inputs=[
            Input.String("text", default="", tooltip="Text to embed"),
            Input.String("api_key", default="", tooltip="OpenAI API key (or set OPENAI_API_KEY env var)"),
            Input.String("model", default="text-embedding-3-small", tooltip="Embedding model")
        ],
        outputs=[
            Output("embedding", NodeType.LIST, tooltip="Embedding vector")
        ],
        effects=["network", "time"],  # Network call, deterministic
        cost=0.1,
        latency=500.0
    )

    def execute(self, text, api_key, model):
        """Generate embedding vector."""
        try:
            import openai
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

        # Use env var if api_key not provided
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OpenAI API key required (provide as input or set OPENAI_API_KEY)")

        client = openai.OpenAI(api_key=key)

        try:
            response = client.embeddings.create(
                model=model,
                input=text
            )
            return (response.data[0].embedding,)
        except Exception as e:
            raise RuntimeError(f"OpenAI API call failed: {e}")


@node("LLMChat")
class LLMChat(Node):
    """Simple LLM chat completion (stateless)."""

    schema = Schema(
        display_name="LLM Chat",
        category="agents",
        description="Get a response from an LLM (stateless, no conversation memory)",
        inputs=[
            Input.String("prompt", default="", tooltip="User prompt"),
            Input.String("system_prompt", default="You are a helpful assistant.", tooltip="System prompt"),
            Input.String("api_key", default="", tooltip="OpenAI API key"),
            Input.String("model", default="gpt-4o-mini", tooltip="Model name"),
            Input.Number("temperature", default=0.7, tooltip="Sampling temperature (0-2)"),
            Input.Int("max_tokens", default=1000, tooltip="Max response tokens")
        ],
        outputs=[
            Output("response", NodeType.STRING, tooltip="LLM response")
        ],
        effects=["network", "random", "time"],  # Network, non-deterministic
        cost=1.0,
        latency=2000.0
    )

    def execute(self, prompt, system_prompt, api_key, model, temperature, max_tokens):
        """Get LLM response."""
        try:
            import openai
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")

        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OpenAI API key required")

        client = openai.OpenAI(api_key=key)

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

            return (response.choices[0].message.content,)
        except Exception as e:
            raise RuntimeError(f"OpenAI API call failed: {e}")


@node("RAGChat")
class RAGChat(Node):
    """RAG (Retrieval-Augmented Generation) chat node."""

    schema = Schema(
        display_name="RAG Chat",
        category="agents",
        description="Chat with context from retrieved documents (RAG pattern)",
        inputs=[
            Input.String("query", default="", tooltip="User query"),
            Input.String("context", default="", tooltip="Retrieved context documents"),
            Input.String("system_prompt", default="You are a helpful assistant. Answer based on the provided context.", tooltip="System prompt"),
            Input.String("api_key", default="", tooltip="OpenAI API key"),
            Input.String("model", default="gpt-4o-mini", tooltip="Model name"),
            Input.Number("temperature", default=0.7, tooltip="Temperature")
        ],
        outputs=[
            Output("response", NodeType.STRING, tooltip="Response based on context")
        ],
        effects=["network", "random", "time"],
        cost=1.5,
        latency=3000.0
    )

    def execute(self, query, context, system_prompt, api_key, model, temperature):
        """Generate response using RAG."""
        try:
            import openai
        except ImportError:
            raise ImportError("openai package not installed")

        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OpenAI API key required")

        client = openai.OpenAI(api_key=key)

        # Construct prompt with context
        if context:
            augmented_prompt = f"""Context information:
{context}

---

Based on the context above, please answer the following question. If the context doesn't contain relevant information, say so.

Question: {query}"""
        else:
            augmented_prompt = query

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": augmented_prompt})

            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=1500
            )

            return (response.choices[0].message.content,)
        except Exception as e:
            raise RuntimeError(f"OpenAI API call failed: {e}")


@node("ConversationalAgent")
class ConversationalAgentNode(Node):
    """Agent with conversation memory (stateful)."""

    schema = Schema(
        display_name="Conversational Agent",
        category="agents",
        description="Chat agent that remembers conversation history across multiple turns",
        inputs=[
            Input.String("message", default="", tooltip="User message"),
            Input.String("agent_id", default="default", tooltip="Unique agent ID for conversation tracking"),
            Input.String("system_prompt", default="You are a helpful assistant.", tooltip="System prompt"),
            Input.String("api_key", default="", tooltip="OpenAI API key"),
            Input.String("model", default="gpt-4o-mini", tooltip="Model name"),
            Input.Int("max_history", default=10, tooltip="Max conversation turns to remember")
        ],
        outputs=[
            Output("response", NodeType.STRING, tooltip="Agent response"),
            Output("history_length", NodeType.INT, tooltip="Number of messages in history")
        ],
        effects=["network", "random", "time", "state"],  # Stateful!
        cost=1.0,
        latency=2000.0
    )

    def execute(self, message, agent_id, system_prompt, api_key, model, max_history):
        """Chat with stateful agent."""
        try:
            import openai
        except ImportError:
            raise ImportError("openai package not installed")

        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OpenAI API key required")

        client = openai.OpenAI(api_key=key)

        # Get or create conversation state
        if agent_id not in _AGENT_STATES:
            _AGENT_STATES[agent_id] = {
                "messages": [],
                "system_prompt": system_prompt
            }

        state = _AGENT_STATES[agent_id]

        # Add system prompt if first message
        if not state["messages"] and system_prompt:
            state["messages"].append({"role": "system", "content": system_prompt})

        # Add user message
        state["messages"].append({"role": "user", "content": message})

        # Truncate history if too long
        if len(state["messages"]) > max_history * 2 + 1:  # *2 for user+assistant pairs, +1 for system
            # Keep system prompt and last N turns
            system_msg = state["messages"][0] if state["messages"][0]["role"] == "system" else None
            recent = state["messages"][-(max_history * 2):]
            state["messages"] = ([system_msg] if system_msg else []) + recent

        try:
            # Get response
            response = client.chat.completions.create(
                model=model,
                messages=state["messages"],
                temperature=0.7
            )

            assistant_message = response.choices[0].message.content

            # Add to history
            state["messages"].append({"role": "assistant", "content": assistant_message})

            history_length = len([m for m in state["messages"] if m["role"] != "system"])

            return (assistant_message, history_length)

        except Exception as e:
            raise RuntimeError(f"OpenAI API call failed: {e}")


@node("ClearAgentHistory")
class ClearAgentHistory(Node):
    """Clear conversation history for an agent."""

    schema = Schema(
        display_name="Clear Agent History",
        category="agents",
        description="Reset conversation history for a conversational agent",
        inputs=[
            Input.String("agent_id", default="default", tooltip="Agent ID to clear"),
        ],
        outputs=[
            Output("success", NodeType.BOOLEAN, tooltip="True if cleared")
        ],
        effects=["state"],
        cost=0.0,
        latency=1.0
    )

    def execute(self, agent_id):
        """Clear agent history."""
        if agent_id in _AGENT_STATES:
            del _AGENT_STATES[agent_id]
        return (True,)
