"""
Tests for traced conversational agents (Phase 2).

Tests ConversationState monoidal structure, compaction strategies,
conversational agents, and traced monoidal category coherence laws.

Critical Laws to Verify:
- Monoid laws (identity, associativity)
- Compaction preserves semantic equivalence
- Agent state threading works correctly
"""

import pytest

from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects import Effect
from quiver.traced import (
    EMPTY_CONVERSATION,
    CompactionStrategy,
    ConversationalAgent,
    ConversationState,
    Message,
    Role,
    create_conversational_agent,
)

# Test types
StrType = DataType("Str", str)


# =================================================================
# Mock LLM for Testing
# =================================================================


class MockLLM(Morphism):
    """Mock LLM that echoes input with a prefix."""

    effects = Effect.NETWORK | Effect.RANDOM | Effect.TIME

    def __init__(self, name="mock_llm", prefix="Response:"):
        super().__init__(name, StrType, StrType)
        self.prefix = prefix
        self.call_count = 0

    def execute_impl(self, data: str) -> str:
        """Echo input with prefix."""
        self.call_count += 1
        return f"{self.prefix} {data}"


# =================================================================
# Test ConversationState Monoidal Laws
# =================================================================


def test_conversation_state_identity_left():
    """Left identity: empty @ state = state"""
    empty = EMPTY_CONVERSATION
    state = ConversationState([Message(Role.USER, "Hello")])

    result = empty @ state

    assert len(result.messages) == len(state.messages)
    assert result.messages == state.messages


def test_conversation_state_identity_right():
    """Right identity: state @ empty = state"""
    state = ConversationState([Message(Role.USER, "Hello")])
    empty = EMPTY_CONVERSATION

    result = state @ empty

    assert len(result.messages) == len(state.messages)
    assert result.messages == state.messages


def test_conversation_state_associativity():
    """Associativity: (a @ b) @ c = a @ (b @ c)"""
    a = ConversationState([Message(Role.USER, "A")])
    b = ConversationState([Message(Role.ASSISTANT, "B")])
    c = ConversationState([Message(Role.USER, "C")])

    left = (a @ b) @ c
    right = a @ (b @ c)

    # Both should have same messages (order preserved)
    assert len(left.messages) == len(right.messages)
    assert left.messages == right.messages


def test_conversation_state_associativity_with_compaction():
    """Associativity holds even with compaction (up to semantic equivalence)."""
    # Use small max_length to trigger compaction
    a = ConversationState([Message(Role.USER, f"A{i}") for i in range(5)], max_length=10)
    b = ConversationState([Message(Role.ASSISTANT, f"B{i}") for i in range(5)], max_length=10)
    c = ConversationState([Message(Role.USER, f"C{i}") for i in range(5)], max_length=10)

    left = (a @ b) @ c
    right = a @ (b @ c)

    # Both should be compacted to max_length
    assert len(left.messages) <= 10
    assert len(right.messages) <= 10

    # Should have same final messages (most recent)
    assert left.messages == right.messages


# =================================================================
# Test Compaction Strategies
# =================================================================


def test_truncate_oldest_compaction():
    """TRUNCATE_OLDEST keeps most recent messages."""
    messages = [Message(Role.USER, f"Message {i}") for i in range(20)]
    state = ConversationState(messages, max_length=10, compaction_strategy=CompactionStrategy.TRUNCATE_OLDEST)

    # Should keep last 10
    assert len(state.messages) == 10
    assert state.messages[0].content == "Message 10"
    assert state.messages[-1].content == "Message 19"


def test_truncate_middle_preserves_system():
    """TRUNCATE_MIDDLE keeps system messages + recent."""
    messages = [
        Message(Role.SYSTEM, "You are helpful"),
        Message(Role.USER, "Q1"),
        Message(Role.ASSISTANT, "A1"),
        Message(Role.USER, "Q2"),
        Message(Role.ASSISTANT, "A2"),
        Message(Role.USER, "Q3"),
        Message(Role.ASSISTANT, "A3"),
        Message(Role.USER, "Q4"),
        Message(Role.ASSISTANT, "A4"),
    ]

    state = ConversationState(messages, max_length=5, compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE)

    # Should keep system + 4 most recent
    assert len(state.messages) == 5
    assert state.messages[0].role == Role.SYSTEM
    assert state.messages[0].content == "You are helpful"
    # Last 4 should be Q3, A3, Q4, A4
    assert state.messages[-1].content == "A4"


def test_add_message_triggers_compaction():
    """Adding messages triggers automatic compaction."""
    state = ConversationState.empty(max_length=3)

    # Add 5 messages
    for i in range(5):
        state = state.add_message(Role.USER, f"Message {i}")

    # Should be compacted to 3
    assert len(state.messages) == 3
    assert state.messages[0].content == "Message 2"
    assert state.messages[-1].content == "Message 4"


def test_summarization_with_summarizer():
    """SUMMARIZE_OLDEST uses provided summarizer function."""

    def simple_summarizer(messages):
        """Simple summarizer: count messages."""
        return f"{len(messages)} messages discussed various topics"

    messages = [Message(Role.USER, f"Q{i}") for i in range(15)]
    state = ConversationState(messages, max_length=10, compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST, summarizer=simple_summarizer)

    # Should summarize oldest messages
    assert len(state.messages) <= 10

    # Should have a summary message
    summary_msg = [m for m in state.messages if "[Summary" in m.content]
    assert len(summary_msg) > 0


def test_summarization_without_summarizer_falls_back():
    """SUMMARIZE_OLDEST without summarizer falls back to truncation."""
    messages = [Message(Role.USER, f"Message {i}") for i in range(20)]
    state = ConversationState(messages, max_length=10, compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST, summarizer=None)

    # Should fall back to truncation
    assert len(state.messages) == 10
    assert state.messages[0].content == "Message 10"


# =================================================================
# Test ConversationalAgent
# =================================================================


def test_conversational_agent_basic():
    """ConversationalAgent remembers conversation history."""
    llm = MockLLM(prefix="Echo:")
    agent = ConversationalAgent(name="test_agent", llm=llm, system_prompt="You are helpful", max_history=10)

    # First query
    response1 = agent.execute("Hello")
    assert "Hello" in response1

    # Check history
    history = agent.get_history()
    assert len(history) == 3  # system + user + assistant
    assert history[0].role == Role.SYSTEM
    assert history[1].content == "Hello"


def test_conversational_agent_stateful():
    """chat_stateful returns new agent without mutating original."""
    llm = MockLLM()
    agent1 = ConversationalAgent(name="agent", llm=llm, max_history=10)

    # Stateful chat
    response, agent2 = agent1.chat_stateful("Hello")

    # agent1 should be unchanged
    assert len(agent1.get_history()) == 0

    # agent2 should have history
    assert len(agent2.get_history()) == 2  # user + assistant


def test_conversational_agent_reset():
    """reset() creates new agent with empty history."""
    llm = MockLLM()
    agent = ConversationalAgent(name="agent", llm=llm, system_prompt="Be helpful", max_history=10)

    # Add some history
    agent.execute("Hello")
    agent.execute("How are you?")

    assert len(agent.get_history()) > 2  # system + exchanges

    # Reset
    new_agent = agent.reset()

    # Should only have system prompt
    assert len(new_agent.get_history()) == 1
    assert new_agent.get_history()[0].role == Role.SYSTEM


def test_conversational_agent_compaction():
    """Agent compacts history when max_history exceeded."""
    llm = MockLLM()
    agent = ConversationalAgent(name="agent", llm=llm, max_history=5, compaction_strategy=CompactionStrategy.TRUNCATE_OLDEST)

    # Add many messages
    for i in range(10):
        agent.execute(f"Query {i}")

    # Should be compacted
    history = agent.get_history()
    assert len(history) <= 5


def test_create_conversational_agent_helper():
    """create_conversational_agent helper function works."""
    llm = MockLLM()
    agent = create_conversational_agent(llm, system_prompt="Be helpful", max_history=15)

    assert isinstance(agent, ConversationalAgent)
    assert agent.max_history == 15
    assert len(agent.get_history()) == 1  # system prompt


# =================================================================
# Test Message and ConversationState Utilities
# =================================================================


def test_message_immutability():
    """Messages are immutable."""
    msg = Message(Role.USER, "Hello")

    with pytest.raises(Exception):  # dataclass frozen=True prevents mutation
        msg.content = "Changed"  # type: ignore


def test_conversation_state_immutability():
    """ConversationState is immutable."""
    state = ConversationState([Message(Role.USER, "Hello")])

    # Adding a message returns new state
    new_state = state.add_message(Role.ASSISTANT, "Hi")

    assert len(state.messages) == 1  # Original unchanged
    assert len(new_state.messages) == 2  # New state has addition


def test_conversation_state_get_messages_for_llm():
    """get_messages_for_llm formats correctly."""
    state = ConversationState(
        [
            Message(Role.SYSTEM, "Be helpful"),
            Message(Role.USER, "Hello"),
            Message(Role.ASSISTANT, "Hi there!"),
        ]
    )

    messages = state.get_messages_for_llm()

    assert len(messages) == 3
    assert messages[0] == {"role": "system", "content": "Be helpful"}
    assert messages[1] == {"role": "user", "content": "Hello"}
    assert messages[2] == {"role": "assistant", "content": "Hi there!"}


def test_conversation_state_total_tokens():
    """total_tokens estimates token count."""
    state = ConversationState(
        [
            Message(Role.USER, "a" * 100),  # ~25 tokens
            Message(Role.ASSISTANT, "b" * 200),  # ~50 tokens
        ]
    )

    tokens = state.total_tokens()
    assert tokens > 0
    assert tokens == 75  # (100 + 200) / 4


def test_conversation_state_bool():
    """Empty conversation is falsy, non-empty is truthy."""
    empty = EMPTY_CONVERSATION
    non_empty = ConversationState([Message(Role.USER, "Hi")])

    assert not empty
    assert non_empty


# =================================================================
# Integration Tests
# =================================================================


def test_multi_turn_conversation():
    """Test multi-turn conversation with agent."""
    llm = MockLLM(prefix="Assistant:")
    agent = ConversationalAgent(name="chatbot", llm=llm, system_prompt="You are a chatbot", max_history=20)

    # Turn 1
    r1 = agent.execute("What's your name?")
    assert "What's your name?" in r1

    # Turn 2
    r2 = agent.execute("Tell me a joke")
    assert "joke" in r2.lower()

    # Turn 3
    r3 = agent.execute("Thanks!")
    assert "Thanks!" in r3

    # Check full history
    history = agent.get_history()
    assert len(history) == 7  # system + 3 exchanges (user + assistant each)


def test_functional_conversation_chain():
    """Test functional style conversation chain."""
    llm = MockLLM()
    agent0 = create_conversational_agent(llm, max_history=10)

    # Chain of stateful calls
    r1, agent1 = agent0.chat_stateful("Hello")
    r2, agent2 = agent1.chat_stateful("How are you?")
    r3, agent3 = agent2.chat_stateful("Goodbye")

    # Each agent should have increasing history
    assert len(agent0.get_history()) == 0
    assert len(agent1.get_history()) == 2
    assert len(agent2.get_history()) == 4
    assert len(agent3.get_history()) == 6


def test_compaction_preserves_recent_context():
    """Compaction keeps most recent context."""
    llm = MockLLM()
    agent = ConversationalAgent(name="agent", llm=llm, max_history=6,  # Small limit
        compaction_strategy=CompactionStrategy.TRUNCATE_OLDEST)

    # Add 10 queries
    for i in range(10):
        agent.execute(f"Query {i}")

    # Should have most recent exchanges
    history = agent.get_history()
    assert len(history) <= 6

    # Last message should be from recent queries
    last_user_msg = [m for m in history if m.role == Role.USER][-1]
    assert "Query 9" in last_user_msg.content or "Query 8" in last_user_msg.content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
