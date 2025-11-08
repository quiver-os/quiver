"""
Conversation state for traced agent morphisms.

Provides ConversationState with monoidal structure for threading
conversation history through LLM agent calls.

The key insight: ConversationState must be a monoid to work with
traced monoidal categories. This means we need:
- Identity element (empty conversation)
- Associative composition operation
- Bounded growth (compaction when too large)

Category Theory:
    ConversationState forms a monoid under concatenation + compaction:
    - Identity: ConversationState([])
    - Operation: state1 @ state2 = compact(state1.messages + state2.messages)
    - Associativity: (a @ b) @ c = a @ (b @ c) ✓
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional


class Role(Enum):
    """Message role in a conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    FUNCTION = "function"  # For function/tool calls


@dataclass(frozen=True)
class Message:
    """
    Immutable message in a conversation.

    Attributes:
        role: Who sent the message (system, user, assistant, function)
        content: Message content
        metadata: Optional metadata (tokens, cost, timestamp, etc.)
    """

    role: Role
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        """Readable representation."""
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"{self.role.value}: {content_preview}"


class CompactionStrategy(Enum):
    """Strategy for compacting conversation history."""

    TRUNCATE_OLDEST = "truncate_oldest"
    """Keep most recent messages, drop oldest (simple, fast)"""

    TRUNCATE_MIDDLE = "truncate_middle"
    """Keep system + recent, drop middle (preserves context)"""

    SUMMARIZE_OLDEST = "summarize_oldest"
    """Summarize old messages into one (requires LLM, expensive)"""

    SLIDING_WINDOW = "sliding_window"
    """Keep sliding window of most recent N messages"""


@dataclass(frozen=True)
class ConversationState:
    """
    Conversation state with monoidal structure.

    This is the traced type U in a conversational agent morphism:
        agent: Query ⊗ ConversationState → Response ⊗ ConversationState

    The monoidal structure allows conversation states to compose:
        state1 @ state2 = compact(state1.messages + state2.messages)

    Attributes:
        messages: Conversation history (immutable list)
        max_length: Maximum number of messages (triggers compaction)
        compaction_strategy: How to compact when max_length exceeded
        summarizer: Optional function to summarize messages (for SUMMARIZE_OLDEST strategy)
        metadata: Optional metadata about the conversation

    Monoid Laws:
        - Identity: ConversationState([]) @ state = state @ ConversationState([]) = state
        - Associativity: (a @ b) @ c = a @ (b @ c)
        - (Compaction preserves associativity up to semantic equivalence)

    Examples:
        >>> # Empty conversation (identity element)
        >>> empty = ConversationState.empty()
        >>>
        >>> # Single message
        >>> state1 = ConversationState([Message(Role.USER, "Hello")])
        >>>
        >>> # Compose conversations
        >>> state2 = ConversationState([Message(Role.ASSISTANT, "Hi there!")])
        >>> combined = state1 @ state2
        >>> len(combined.messages)  # 2
        >>>
        >>> # Compaction when too large
        >>> state = ConversationState([], max_length=10)
        >>> for i in range(15):
        ...     state = state.add_message(Role.USER, f"Message {i}")
        >>> len(state.messages)  # 10 (compacted)
    """

    messages: tuple[Message, ...] = field(default_factory=tuple)
    max_length: int = 20  # Default: keep 20 messages
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST
    summarizer: Optional[Callable[[list[Message]], str]] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate and convert messages to immutable tuple."""
        # Ensure messages is a tuple (immutable)
        if isinstance(self.messages, list):
            object.__setattr__(self, "messages", tuple(self.messages))

        # Compact if needed on construction
        if len(self.messages) > self.max_length:
            compacted = self._compact_if_needed()
            object.__setattr__(self, "messages", compacted.messages)
            object.__setattr__(self, "metadata", compacted.metadata)

    @staticmethod
    def empty(
        max_length: int = 20,
        compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST,
        summarizer: Optional[Callable[[list[Message]], str]] = None,
    ) -> ConversationState:
        """
        Create empty conversation (identity element).

        Args:
            max_length: Maximum messages before compaction
            compaction_strategy: How to compact
            summarizer: Optional summarizer function for SUMMARIZE_OLDEST strategy

        Returns:
            Empty ConversationState
        """
        return ConversationState(
            messages=tuple(), max_length=max_length, compaction_strategy=compaction_strategy, summarizer=summarizer
        )

    def __matmul__(self, other: ConversationState) -> ConversationState:
        """
        Monoidal composition: concatenate and compact.

        This is the @ operator, matching Quiver's tensor product notation.

        Args:
            other: Another conversation state

        Returns:
            Combined conversation state (compacted if needed)

        Examples:
            >>> state1 = ConversationState([Message(Role.USER, "Hi")])
            >>> state2 = ConversationState([Message(Role.ASSISTANT, "Hello!")])
            >>> combined = state1 @ state2
            >>> len(combined.messages)  # 2
        """
        # Concatenate messages
        combined_messages = list(self.messages) + list(other.messages)

        # Use max of the two max_lengths
        max_len = max(self.max_length, other.max_length)

        # Prefer non-default strategy if either has one
        strategy = (
            other.compaction_strategy
            if self.compaction_strategy == CompactionStrategy.TRUNCATE_OLDEST
            else self.compaction_strategy
        )

        # Prefer non-None summarizer
        summarizer = other.summarizer if self.summarizer is None else self.summarizer

        # Merge metadata
        combined_metadata = {**self.metadata, **other.metadata}

        # Create new state
        new_state = ConversationState(
            messages=combined_messages,
            max_length=max_len,
            compaction_strategy=strategy,
            summarizer=summarizer,
            metadata=combined_metadata,
        )

        # Compact if needed
        return new_state._compact_if_needed()

    def add_message(self, role: Role, content: str, metadata: Optional[dict] = None) -> ConversationState:
        """
        Add a message to the conversation.

        Args:
            role: Message role
            content: Message content
            metadata: Optional message metadata

        Returns:
            New ConversationState with added message
        """
        msg = Message(role, content, metadata or {})
        new_messages = list(self.messages) + [msg]

        new_state = ConversationState(
            messages=new_messages,
            max_length=self.max_length,
            compaction_strategy=self.compaction_strategy,
            summarizer=self.summarizer,
            metadata=self.metadata,
        )

        return new_state._compact_if_needed()

    def _compact_if_needed(self) -> ConversationState:
        """
        Compact conversation if it exceeds max_length.

        Returns:
            ConversationState (possibly compacted)
        """
        if len(self.messages) <= self.max_length:
            return self

        # Apply compaction strategy
        if self.compaction_strategy == CompactionStrategy.TRUNCATE_OLDEST:
            return self._truncate_oldest()
        elif self.compaction_strategy == CompactionStrategy.TRUNCATE_MIDDLE:
            return self._truncate_middle()
        elif self.compaction_strategy == CompactionStrategy.SLIDING_WINDOW:
            return self._sliding_window()
        elif self.compaction_strategy == CompactionStrategy.SUMMARIZE_OLDEST:
            return self._summarize_oldest()
        else:
            return self._truncate_oldest()  # Default fallback

    def _truncate_oldest(self) -> ConversationState:
        """
        Keep most recent max_length messages.

        Simple and fast, but loses context from early conversation.
        """
        kept_messages = self.messages[-self.max_length :]
        return ConversationState(
            messages=kept_messages,
            max_length=self.max_length,
            compaction_strategy=self.compaction_strategy,
            metadata={**self.metadata, "compacted": True, "strategy": "truncate_oldest"},
        )

    def _truncate_middle(self) -> ConversationState:
        """
        Keep system messages + recent messages, drop middle.

        Preserves important system context while keeping recent history.
        """
        # Separate system messages from others
        system_msgs = [m for m in self.messages if m.role == Role.SYSTEM]
        other_msgs = [m for m in self.messages if m.role != Role.SYSTEM]

        # Calculate how many non-system messages we can keep
        available = self.max_length - len(system_msgs)

        if available <= 0:
            # Too many system messages, just keep those
            kept = system_msgs[: self.max_length]
        else:
            # Keep system + most recent non-system
            kept = system_msgs + other_msgs[-available:]

        return ConversationState(
            messages=tuple(kept),
            max_length=self.max_length,
            compaction_strategy=self.compaction_strategy,
            metadata={**self.metadata, "compacted": True, "strategy": "truncate_middle"},
        )

    def _sliding_window(self) -> ConversationState:
        """
        Keep sliding window of most recent messages.

        Alias for truncate_oldest, but clearer intent.
        """
        return self._truncate_oldest()

    def _summarize_oldest(self) -> ConversationState:
        """
        Summarize old messages into a single summary message.

        Requires a summarizer function to be provided. If none is available,
        falls back to truncation.

        The summarizer receives a list of messages and returns a summary string.
        This summary replaces the old messages as a single ASSISTANT message.

        Returns:
            ConversationState with oldest messages summarized
        """
        if self.summarizer is None:
            # No summarizer provided, fall back to truncation
            return self._truncate_oldest()

        # Separate system messages from others
        system_msgs = [m for m in self.messages if m.role == Role.SYSTEM]
        other_msgs = [m for m in self.messages if m.role != Role.SYSTEM]

        # If we're not over the limit, just return
        total = len(system_msgs) + len(other_msgs)
        if total <= self.max_length:
            return self

        # Calculate how many to summarize (keep recent half, summarize old half)
        keep_recent = self.max_length // 2
        to_summarize = other_msgs[:-keep_recent] if len(other_msgs) > keep_recent else []

        if not to_summarize:
            # Nothing to summarize, fall back to truncation
            return self._truncate_oldest()

        # Summarize the old messages
        try:
            summary_text = self.summarizer(to_summarize)
            summary_msg = Message(
                role=Role.ASSISTANT,
                content=f"[Summary of previous conversation: {summary_text}]",
                metadata={"summarized_count": len(to_summarize), "strategy": "summarize_oldest"},
            )

            # Build new message list: system + summary + recent
            kept_msgs = system_msgs + [summary_msg] + other_msgs[-keep_recent:]

            return ConversationState(
                messages=tuple(kept_msgs),
                max_length=self.max_length,
                compaction_strategy=self.compaction_strategy,
                summarizer=self.summarizer,
                metadata={**self.metadata, "compacted": True, "strategy": "summarize_oldest"},
            )
        except Exception:
            # Summarization failed, fall back to truncation
            return self._truncate_oldest()

    def total_tokens(self) -> int:
        """
        Estimate total tokens in conversation.

        Returns:
            Approximate token count (rough estimate: 4 chars ≈ 1 token)
        """
        total_chars = sum(len(m.content) for m in self.messages)
        return total_chars // 4  # Rough approximation

    def get_messages_for_llm(self) -> list[dict]:
        """
        Convert messages to LLM API format.

        Returns:
            List of message dicts suitable for OpenAI/Anthropic APIs

        Examples:
            >>> state = ConversationState([
            ...     Message(Role.SYSTEM, "You are helpful"),
            ...     Message(Role.USER, "Hello")
            ... ])
            >>> state.get_messages_for_llm()
            [{'role': 'system', 'content': 'You are helpful'},
             {'role': 'user', 'content': 'Hello'}]
        """
        return [{"role": msg.role.value, "content": msg.content} for msg in self.messages]

    def __len__(self) -> int:
        """Return number of messages."""
        return len(self.messages)

    def __bool__(self) -> bool:
        """Empty conversation is False, non-empty is True."""
        return len(self.messages) > 0

    def __repr__(self) -> str:
        """Readable representation."""
        preview = f"{len(self.messages)} messages"
        if self.messages:
            first = str(self.messages[0])
            preview += f" (first: {first})"
        return f"ConversationState({preview})"


# Monoid identity
EMPTY_CONVERSATION = ConversationState.empty()
"""Identity element for conversation state monoid."""
