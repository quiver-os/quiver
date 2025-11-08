"""
Conversational agent with traced state management.

Provides ConversationalAgent wrapper that combines an LLM morphism with
automatic conversation history threading via TracedMorphism.

This implements the "agent with memory" pattern using Quiver's traced
monoidal category foundation.

Examples:
    >>> from quiver.connectors import OpenAIChat
    >>> from quiver.traced import ConversationalAgent, ConversationState, Role
    >>>
    >>> # Create LLM
    >>> llm = OpenAIChat(...)
    >>>
    >>> # Wrap as conversational agent
    >>> agent = ConversationalAgent(
    ...     llm=llm,
    ...     system_prompt="You are a helpful assistant",
    ...     max_history=20
    ... )
    >>>
    >>> # Use it - conversation is automatically tracked
    >>> response1 = agent.chat("Hello!")
    >>> response2 = agent.chat("What did I just say?")  # Remembers context
    >>>
    >>> # Or use functional style (immutable)
    >>> response1, agent2 = agent.chat_stateful("Hello!")
    >>> response2, agent3 = agent2.chat_stateful("What did I just say?")
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from ..core.morphism import Morphism
from ..core.types import DataType
from ..effects import Effect, IO
from .conversation import CompactionStrategy, ConversationState, Message, Role

# Type aliases
StrType = DataType("Str", str)


class ConversationalAgent(Morphism[str, str]):
    """
    LLM agent with automatic conversation history.

    Wraps an LLM morphism and threads ConversationState through calls,
    providing automatic memory of the conversation.

    Under the hood, this uses TracedMorphism to hide the state threading
    complexity from the user.

    Attributes:
        llm: The underlying LLM morphism
        state: Current conversation state (mutable for imperative API)
        system_prompt: Optional system message prepended to all conversations

    Examples:
        >>> # Create agent
        >>> agent = ConversationalAgent(
        ...     llm=OpenAIChat(..., temperature=0.7),
        ...     system_prompt="You are a helpful coding assistant",
        ...     max_history=15
        ... )
        >>>
        >>> # Chat (imperative style - updates state)
        >>> response = agent.chat("How do I reverse a list in Python?")
        >>> # Agent remembers this for next call
        >>>
        >>> # Chat (functional style - returns new agent)
        >>> response, new_agent = agent.chat_stateful("Thanks!")
        >>> # original agent unchanged, new_agent has updated history
    """

    def __init__(
        self,
        name: str,
        llm: Morphism,
        system_prompt: Optional[str] = None,
        max_history: int = 20,
        compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_MIDDLE,
        summarizer: Optional[Callable[[list[Message]], str]] = None,
    ):
        """
        Create a conversational agent.

        Args:
            name: Agent name
            llm: LLM morphism to use for responses
            system_prompt: Optional system message
            max_history: Maximum conversation history length
            compaction_strategy: How to compact when history exceeds max
            summarizer: Optional summarizer function for SUMMARIZE_OLDEST strategy
        """
        super().__init__(name, StrType, StrType, cost=llm.cost, latency=llm.latency)

        self.llm = llm
        self.system_prompt = system_prompt
        self.max_history = max_history
        self.compaction_strategy = compaction_strategy
        self.summarizer = summarizer

        # Initialize conversation state
        self.state = ConversationState.empty(max_length=max_history, compaction_strategy=compaction_strategy, summarizer=summarizer)

        # Add system prompt if provided
        if system_prompt:
            self.state = self.state.add_message(Role.SYSTEM, system_prompt)

        # Inherit effects from LLM
        self.effects = llm.effects

    def execute_impl(self, query: str) -> str:
        """
        Execute agent (imperative - mutates state).

        This is the imperative interface that updates the agent's state
        as a side effect. For functional/immutable style, use chat_stateful().

        Args:
            query: User query

        Returns:
            Agent response
        """
        # Add user message to state
        self.state = self.state.add_message(Role.USER, query)

        # Get messages for LLM
        messages = self.state.get_messages_for_llm()

        # Call LLM (assuming it accepts messages format)
        # This is a simplified interface - real implementation would need
        # to adapt based on the specific LLM's API
        response = self._call_llm(messages)

        # Add assistant response to state
        self.state = self.state.add_message(Role.ASSISTANT, response)

        return response

    def _call_llm(self, messages: list[dict]) -> str:
        """
        Call the underlying LLM with messages.

        This adapts the messages format to whatever the LLM expects.

        Args:
            messages: List of message dicts

        Returns:
            LLM response text
        """
        # For now, we'll format messages as a single string
        # Real implementation would depend on LLM's interface
        formatted_input = self._format_messages_for_llm(messages)
        return self.llm.execute(formatted_input)

    def _format_messages_for_llm(self, messages: list[dict]) -> str:
        """
        Format messages for LLM input.

        This is a simple implementation that concatenates messages.
        Subclasses or LLM-specific wrappers should override this.

        Args:
            messages: Message dicts

        Returns:
            Formatted string for LLM
        """
        lines = []
        for msg in messages:
            role = msg["role"].upper()
            content = msg["content"]
            lines.append(f"{role}: {content}")
        return "\n\n".join(lines)

    def chat_stateful(self, query: str) -> tuple[str, ConversationalAgent]:
        """
        Chat and return (response, new_agent) with updated state.

        This is the pure/functional interface that doesn't mutate the agent.

        Args:
            query: User query

        Returns:
            Tuple of (response, new_agent) where new_agent has updated history

        Examples:
            >>> response1, agent2 = agent.chat_stateful("Hello")
            >>> response2, agent3 = agent2.chat_stateful("How are you?")
            >>> # agent, agent2, agent3 are all different objects
        """
        # Add user message
        new_state = self.state.add_message(Role.USER, query)

        # Get response
        messages = new_state.get_messages_for_llm()
        response = self._call_llm(messages)

        # Add assistant response
        final_state = new_state.add_message(Role.ASSISTANT, response)

        # Create new agent with updated state
        new_agent = self._with_state(final_state)

        return (response, new_agent)

    def _with_state(self, new_state: ConversationState) -> ConversationalAgent:
        """
        Create a new agent with updated state.

        Args:
            new_state: New conversation state

        Returns:
            New ConversationalAgent with same config but updated state
        """
        new_agent = ConversationalAgent(
            name=self.name,
            llm=self.llm,
            system_prompt=None,  # Already in state
            max_history=self.max_history,
            compaction_strategy=self.compaction_strategy,
            summarizer=self.summarizer,
        )
        new_agent.state = new_state
        return new_agent

    def reset(self) -> ConversationalAgent:
        """
        Create a new agent with conversation reset.

        Returns:
            New agent with empty conversation (except system prompt)
        """
        return ConversationalAgent(
            name=self.name,
            llm=self.llm,
            system_prompt=self.system_prompt,
            max_history=self.max_history,
            compaction_strategy=self.compaction_strategy,
            summarizer=self.summarizer,
        )

    def get_history(self) -> list[Message]:
        """
        Get current conversation history.

        Returns:
            List of messages in conversation
        """
        return list(self.state.messages)

    def get_history_summary(self) -> str:
        """
        Get human-readable summary of conversation history.

        Returns:
            Formatted conversation history
        """
        lines = [f"Conversation History ({len(self.state)} messages):"]
        for i, msg in enumerate(self.state.messages, 1):
            role = msg.role.value.upper()
            preview = msg.content[:80] + "..." if len(msg.content) > 80 else msg.content
            lines.append(f"  {i}. {role}: {preview}")

        if self.state.metadata.get("compacted"):
            strategy = self.state.metadata.get("strategy", "unknown")
            lines.append(f"\n  [History compacted using: {strategy}]")

        return "\n".join(lines)

    def __repr__(self) -> str:
        """Readable representation."""
        hist_len = len(self.state)
        return f"ConversationalAgent({self.name}, history={hist_len}/{self.max_history})"


def create_conversational_agent(
    llm: Morphism,
    name: Optional[str] = None,
    system_prompt: Optional[str] = None,
    max_history: int = 20,
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_MIDDLE,
    summarizer: Optional[Callable[[list[Message]], str]] = None,
) -> ConversationalAgent:
    """
    Convenience function to create a conversational agent.

    Args:
        llm: LLM morphism
        name: Optional agent name (defaults to llm.name + "_agent")
        system_prompt: Optional system message
        max_history: Max conversation history length
        compaction_strategy: How to compact history
        summarizer: Optional summarizer for SUMMARIZE_OLDEST

    Returns:
        ConversationalAgent

    Examples:
        >>> from quiver.connectors import OpenAIChat
        >>> from quiver.traced import create_conversational_agent
        >>>
        >>> llm = OpenAIChat(api_key="...", temperature=0.7)
        >>> agent = create_conversational_agent(
        ...     llm,
        ...     system_prompt="You are a helpful assistant",
        ...     max_history=15
        ... )
    """
    agent_name = name or f"{llm.name}_agent"
    return ConversationalAgent(
        name=agent_name,
        llm=llm,
        system_prompt=system_prompt,
        max_history=max_history,
        compaction_strategy=compaction_strategy,
        summarizer=summarizer,
    )
