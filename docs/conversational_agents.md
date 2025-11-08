# Conversational Agents with Memory

This guide explains how to build LLM agents with automatic conversation history using Quiver's traced monoidal category foundation.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [ConversationState: Monoidal Structure](#conversationstate-monoidal-structure)
- [Compaction Strategies](#compaction-strategies)
- [ConversationalAgent](#conversationalagent)
- [Advanced Patterns](#advanced-patterns)
- [Category Theory Perspective](#category-theory-perspective)
- [Examples](#examples)

## Overview

Conversational agents need to remember conversation history to provide context-aware responses. Quiver provides a mathematically rigorous foundation for this using **traced monoidal categories**.

### Key Concepts

- **ConversationState**: Immutable conversation history with monoidal structure
- **Compaction**: Automatic history management when conversation grows too long
- **Conversational**Agent**: High-level wrapper that handles state threading
- **Traced Morphisms**: Category-theoretic foundation for feedback loops

### Why Traced Monoidal Categories?

Traditional stateful agents use mutable state, which:
- Breaks referential transparency
- Makes testing difficult
- Doesn't compose cleanly

Quiver's approach:
- State is **immutable** (new state on each turn)
- State composition is a **monoid** (identity + associativity)
- State threading is **automatic** via traced morphisms
- Composes **categorically** with other morphisms

## Quick Start

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent, CompactionStrategy

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

# Wrap as conversational agent
agent = create_conversational_agent(
    llm,
    system_prompt="You are a helpful coding assistant",
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Chat - history is automatic!
response1 = agent.execute("How do I reverse a list in Python?")
print(response1)

response2 = agent.execute("Can you show me an example?")
# Agent remembers the question about reversing lists!
print(response2)

# Check history
print(agent.get_history_summary())
```

## ConversationState: Monoidal Structure

`ConversationState` is the foundation - it stores conversation history with proper category-theoretic structure.

### Creating ConversationState

```python
from quiver.traced import ConversationState, Message, Role

# Empty conversation (identity element)
empty = ConversationState.empty()

# With messages
state = ConversationState([
    Message(Role.SYSTEM, "You are helpful"),
    Message(Role.USER, "Hello"),
    Message(Role.ASSISTANT, "Hi there!")
])

# Add a message (returns new state)
new_state = state.add_message(Role.USER, "How are you?")
```

### Monoidal Composition

States compose via the `@` operator (monoidal product):

```python
state1 = ConversationState([Message(Role.USER, "Hello")])
state2 = ConversationState([Message(Role.ASSISTANT, "Hi!")])

# Compose conversations
combined = state1 @ state2
# Result: ConversationState with both messages
```

### Monoid Laws

ConversationState satisfies monoid laws:

**Identity**:
```python
empty @ state == state @ empty == state
```

**Associativity**:
```python
(a @ b) @ c == a @ (b @ c)
```

These laws hold even with compaction (up to semantic equivalence).

### Immutability

ConversationState is **immutable**:

```python
state1 = ConversationState([Message(Role.USER, "Hi")])
state2 = state1.add_message(Role.ASSISTANT, "Hello")

# state1 is unchanged
assert len(state1.messages) == 1
assert len(state2.messages) == 2
```

## Compaction Strategies

Conversations can grow unbounded. Quiver provides automatic compaction when history exceeds `max_length`.

### Available Strategies

| Strategy | Behavior | Use When |
|----------|----------|----------|
| `TRUNCATE_OLDEST` | Keep most recent messages | Simple, fast, okay to lose early context |
| `TRUNCATE_MIDDLE` | Keep system + recent, drop middle | Preserve important system prompt |
| `SLIDING_WINDOW` | Alias for TRUNCATE_OLDEST | Clearer intent for sliding window |
| `SUMMARIZE_OLDEST` | LLM summarizes old messages | Preserve semantic context (requires LLM) |

### TRUNCATE_OLDEST

Simplest strategy - keeps most recent messages:

```python
state = ConversationState.empty(
    max_length=10,
    compaction_strategy=CompactionStrategy.TRUNCATE_OLDEST
)

# Add 20 messages
for i in range(20):
    state = state.add_message(Role.USER, f"Message {i}")

# Only last 10 remain
assert len(state.messages) == 10
assert state.messages[0].content == "Message 10"
```

### TRUNCATE_MIDDLE

Preserves system messages + recent history:

```python
state = ConversationState(
    [Message(Role.SYSTEM, "Important context")] +
    [Message(Role.USER, f"Q{i}") for i in range(20)],
    max_length=10,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# System message preserved!
assert state.messages[0].role == Role.SYSTEM
# Plus 9 most recent messages
assert len(state.messages) == 10
```

### SUMMARIZE_OLDEST

Uses an LLM to summarize old messages (most sophisticated but expensive):

```python
def my_summarizer(messages: list[Message]) -> str:
    """Summarize a list of messages."""
    # Use an LLM to generate summary
    llm = OpenAIChat(...)
    text = "\\n".join([f"{m.role}: {m.content}" for m in messages])
    return llm.execute(f"Summarize this conversation:\\n{text}")

state = ConversationState.empty(
    max_length=20,
    compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST,
    summarizer=my_summarizer
)

# When history > 20, oldest messages get summarized
```

### Custom Compaction

You can also define custom strategies by subclassing `ConversationState` and overriding `_compact_if_needed()`.

## ConversationalAgent

High-level wrapper that handles state threading automatically.

### Creating an Agent

```python
from quiver.connectors import OpenAIChat
from quiver.traced import ConversationalAgent

llm = OpenAIChat(...)

agent = ConversationalAgent(
    name="my_assistant",
    llm=llm,
    system_prompt="You are a helpful assistant",
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)
```

### Two Interaction Styles

**Imperative (Stateful)**:
```python
# State is mutated as a side effect
response1 = agent.execute("Hello")
response2 = agent.execute("How are you?")

# agent.state has been updated
history = agent.get_history()
```

**Functional (Immutable)**:
```python
# Returns (response, new_agent)
response1, agent2 = agent.chat_stateful("Hello")
response2, agent3 = agent2.chat_stateful("How are you?")

# agent, agent2, agent3 are all different objects
assert len(agent.get_history()) == 0
assert len(agent2.get_history()) == 2
assert len(agent3.get_history()) == 4
```

### Agent Methods

```python
# Chat (imperative)
response = agent.execute("Your query")

# Chat (functional)
response, new_agent = agent.chat_stateful("Your query")

# Get history
messages = agent.get_history()

# Get formatted summary
summary = agent.get_history_summary()

# Reset conversation
fresh_agent = agent.reset()
```

## Advanced Patterns

### Pattern 1: Multi-Turn Conversation

```python
agent = create_conversational_agent(llm, system_prompt="You are a tutor")

# Multi-turn conversation
agent.execute("I want to learn Python")
agent.execute("How do I define a function?")
agent.execute("Can you show an example?")
agent.execute("What about parameters?")

# Agent remembers entire conversation
history = agent.get_history()
```

### Pattern 2: Branching Conversations

```python
# Start conversation
agent = create_conversational_agent(llm)
response1, agent1 = agent.chat_stateful("Tell me about cats")

# Branch 1: Continue about cats
response2a, agent2a = agent1.chat_stateful("What breeds exist?")

# Branch 2: Switch to dogs (same starting point)
response2b, agent2b = agent1.chat_stateful("Actually, tell me about dogs")

# agent2a and agent2b have different histories!
```

### Pattern 3: Compaction with Custom Summarizer

```python
# Create summarizer LLM
summarizer_llm = OpenAI Chat(..., temperature=0.0)  # Deterministic

def summarize_conversation(messages: list[Message]) -> str:
    """Summarize old messages."""
    text = "\\n".join([f"{m.role.value}: {m.content}" for m in messages])
    prompt = f"Briefly summarize this conversation:\\n{text}"
    return summarizer_llm.execute(prompt)

# Agent with summarization
agent = ConversationalAgent(
    name="smart_agent",
    llm=main_llm,
    max_history=30,
    compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST,
    summarizer=summarize_conversation
)

# Long conversation will trigger summarization
for i in range(50):
    agent.execute(f"Question {i}")

# Old messages are summarized, not lost!
```

### Pattern 4: Conversation Logging

```python
agent = create_conversational_agent(llm)

# Track all exchanges
conversation_log = []

for query in user_queries:
    response = agent.execute(query)
    conversation_log.append({
        "user": query,
        "assistant": response,
        "history_length": len(agent.get_history()),
        "compacted": agent.state.metadata.get("compacted", False)
    })

# Analyze conversation
import pandas as pd
df = pd.DataFrame(conversation_log)
print(df)
```

### Pattern 5: State Serialization

```python
# Save conversation state
import json

state = agent.state
state_dict = {
    "messages": [
        {"role": m.role.value, "content": m.content, "metadata": m.metadata}
        for m in state.messages
    ],
    "max_length": state.max_length,
    "metadata": state.metadata
}

with open("conversation.json", "w") as f:
    json.dump(state_dict, f)

# Load conversation state
with open("conversation.json", "r") as f:
    loaded_dict = json.load(f)

loaded_state = ConversationState(
    messages=[
        Message(Role(m["role"]), m["content"], m.get("metadata", {}))
        for m in loaded_dict["messages"]
    ],
    max_length=loaded_dict["max_length"],
    metadata=loaded_dict.get("metadata", {})
)

# Resume conversation
agent.state = loaded_state
```

## Category Theory Perspective

### Traced Monoidal Category

Conceptually, a conversational agent is a morphism:

```
agent: Query ⊗ ConversationState → Response ⊗ ConversationState
```

The **trace operator** "bends the wire back", creating:

```
Tr(agent): Query → Response
```

With automatic state threading (ConversationState flows through).

### Why This Works

1. **ConversationState is a monoid**:
   - Identity: `empty`
   - Operation: `@` (concatenation + compaction)
   - Laws: identity, associativity

2. **Compaction preserves monoid laws**:
   - `(a @ b) @ c` is compacted the same as `a @ (b @ c)`
   - Compaction is associative up to **semantic equivalence**

3. **Immutability enables composition**:
   - No hidden mutations
   - Pure state transforms
   - Categor ical laws hold

### Comparison to Traditional Approaches

| Approach | State | Composition | Testability |
|----------|-------|-------------|-------------|
| **Mutable State** | Mutated | Breaks | Hard to test |
| **Manual Threading** | Explicit | Verbose | Error-prone |
| **Traced Morphisms** | Immutable | Automatic | Easy to test |

## Examples

### Example 1: Coding Assistant

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent, CompactionStrategy

llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7
)

coding_assistant = create_conversational_agent(
    llm,
    name="coding_assistant",
    system_prompt=\"\"\"You are an expert Python programmer.
    Help users write clean, efficient code.
    Provide examples when asked.\"\"\",
    max_history=15,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Use it
coding_assistant.execute("How do I read a CSV file?")
coding_assistant.execute("What if it's very large?")
coding_assistant.execute("Show me an example with pandas")

print(coding_assistant.get_history_summary())
```

### Example 2: Research Assistant

```python
research_assistant = create_conversational_agent(
    llm,
    system_prompt=\"\"\"You are a research assistant.
    Help synthesize information from multiple sources.
    Remember previous papers discussed.\"\"\",
    max_history=30,
    compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST,
    summarizer=lambda msgs: summarizer_llm.execute(
        f"Summarize: {[m.content for m in msgs]}"
    )
)

# Multi-paper discussion
research_assistant.execute("What does Paper A say about X?")
research_assistant.execute("How does Paper B compare?")
research_assistant.execute("Are there contradictions?")
research_assistant.execute("Synthesize a conclusion")

# Old discussions are summarized, not lost
```

### Example 3: Tutoring System

```python
tutor = create_conversational_agent(
    llm,
    system_prompt="You are a patient tutor teaching algebra",
    max_history=25
)

# Adaptive tutoring
tutor.execute("I don't understand quadratic equations")
tutor.execute("Can you explain with a simple example?")
tutor.execute("I still don't get it")  # Tutor adapts based on history
tutor.execute("Oh! Now I understand. What about factoring?")
```

### Example 4: Multi-Agent Collaboration

```python
# Create specialized agents
planner = create_conversational_agent(llm1, system_prompt="You plan tasks")
executor = create_conversational_agent(llm2, system_prompt="You execute tasks")
reviewer = create_conversational_agent(llm3, system_prompt="You review results")

# Workflow
task = "Build a web scraper"

# Planner
plan, planner = planner.chat_stateful(f"Plan: {task}")

# Executor (gets the plan)
code, executor = executor.chat_stateful(f"Execute this plan:\\n{plan}")

# Reviewer
feedback, reviewer = reviewer.chat_stateful(f"Review:\\n{code}")

# Planner refines (remembers original plan)
refined, planner = planner.chat_stateful(f"Refine based on: {feedback}")
```

### Example 5: Debugging Assistant

```python
debugger = create_conversational_agent(
    llm,
    system_prompt="You help debug code by asking clarifying questions",
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Iterative debugging
debugger.execute("My code raises KeyError")
debugger.execute("Here's the code: [paste]")
debugger.execute("The key is 'user_id'")
debugger.execute("It happens on line 42")
debugger.execute("Oh! The dict comes from an API")

# Debugger has full context
solution = debugger.execute("How do I fix it?")
```

## Troubleshooting

### History Growing Too Large

**Symptom**: Memory usage increases, responses slow down

**Solution**: Lower `max_history` or use better compaction

```python
# Before (too large)
agent = create_conversational_agent(llm, max_history=100)

# After (more reasonable)
agent = create_conversational_agent(
    llm,
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)
```

### Losing Important Context

**Symptom**: Agent forgets earlier conversation

**Solution**: Use `TRUNCATE_MIDDLE` or `SUMMARIZE_OLDEST`

```python
agent = create_conversational_agent(
    llm,
    max_history=25,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE  # Keeps system prompt
)
```

### Agent Doesn't Remember

**Symptom**: Each response seems independent

**Cause**: Using imperative style but creating new agent each time

```python
# ✗ Wrong - creates new agent each time
for query in queries:
    agent = create_conversational_agent(llm)
    agent.execute(query)  # No memory!

# ✓ Right - reuse same agent
agent = create_conversational_agent(llm)
for query in queries:
    agent.execute(query)  # Remembers!
```

### Compaction Too Aggressive

**Symptom**: Important messages being dropped

**Solution**: Increase `max_history` or use summarization

```python
agent = create_conversational_agent(
    llm,
    max_history=50,  # Larger history
    compaction_strategy=CompactionStrategy.SUMMARIZE_OLDEST,
    summarizer=my_summarizer  # Preserve meaning
)
```

## See Also

- [LLM Integration Guide](./llm_integration.md) - Non-determinism, costs, caching
- [Traced Monoidal Categories](./traced_monoidal_categories.md) - Mathematical foundation
- [Effect System Documentation](./effect_system_proposal.md) - Effect tracking
- [IO Monad Implementation](./io_monad_implementation.md) - Pure composition

## Next Steps

After mastering conversational agents, explore:

1. **Custom Compaction**: Implement domain-specific history management
2. **Multi-Agent Systems**: Compose multiple agents categorically
3. **Agent Pipelines**: `agent1 >> agent2 >> agent3` with shared context
4. **Formal Verification**: Prove properties of agent behavior using category theory

Ready to build more sophisticated agent systems? Check out the [Multi-Agent Orchestration Guide](./multi_agent_orchestration.md).
