"""
Layer 5: Traced Monoidal Category

This module implements traced monoidal category structure for Quiver,
enabling feedback loops, stateful computations, and streaming operations.

A traced monoidal category extends a monoidal category with a trace operator
that allows "bending wires back" - connecting output channels to input channels
to create feedback loops.

Key concepts:
- TracedMorphism: A morphism with automatic state threading
- StreamMorphism: A morphism operating on infinite streams
- trace(): The fundamental trace operator Tr^U_X,Y: (X ⊗ U → Y ⊗ U) → (X → Y)
- trace_until(): Trace with termination condition (for pagination, iteration)
- trace_stream(): Trace over infinite streams (for real-time processing)

Mathematical foundation:
The trace operator satisfies:
1. Naturality in X and Y
2. Dinaturality in U
3. Vanishing: Tr(σ) = id
4. Superposing: Tr(f ⊗ g) = Tr(f) ⊗ g
5. Yanking: Tr(σ) = id
"""

from quiver.traced.agent import ConversationalAgent, create_conversational_agent
from quiver.traced.conversation import (
    EMPTY_CONVERSATION,
    CompactionStrategy,
    ConversationState,
    Message,
    Role,
)
from quiver.traced.morphism import IteratedMorphism, TracedMorphism
from quiver.traced.operators import lift_to_stream, trace, trace_stream, trace_until
from quiver.traced.stream import StatefulStreamMorphism, StreamMorphism

__all__ = [
    "TracedMorphism",
    "IteratedMorphism",
    "StreamMorphism",
    "StatefulStreamMorphism",
    "trace",
    "trace_until",
    "trace_stream",
    "lift_to_stream",
    # Conversation state
    "ConversationState",
    "Message",
    "Role",
    "CompactionStrategy",
    "EMPTY_CONVERSATION",
    # Conversational agents
    "ConversationalAgent",
    "create_conversational_agent",
]
