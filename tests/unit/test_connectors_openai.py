"""
Tests for OpenAI connector.

Tests the OpenAI connector functionality including:
- Chat completions
- Text completions
- Embeddings
- Error handling
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from quiver.core import DataType, execute


# =================================================================
# Test Fixtures
# =================================================================


@pytest.fixture
def types():
    """Common types for testing."""
    Text = DataType("Text", str)
    Summary = DataType("Summary", str)
    Embedding = DataType("Embedding", list)
    Params = DataType("Params", dict)
    return {"Text": Text, "Summary": Summary, "Embedding": Embedding, "Params": Params}


@pytest.fixture
def mock_openai():
    """Mock openai library."""
    with patch("quiver.connectors.openai.openai") as mock:
        # Create mock client
        mock_client = MagicMock()

        # Mock chat completion response
        mock_chat_response = MagicMock()
        mock_chat_response.choices = [MagicMock()]
        mock_chat_response.choices[0].message.content = "This is a summary."

        # Mock completion response
        mock_completion_response = MagicMock()
        mock_completion_response.choices = [MagicMock()]
        mock_completion_response.choices[0].text = "Generated text."

        # Mock embedding response
        mock_embedding_response = MagicMock()
        mock_embedding_response.data = [MagicMock()]
        mock_embedding_response.data[0].embedding = [0.1, 0.2, 0.3]

        # Setup client methods
        mock_client.chat.completions.create.return_value = mock_chat_response
        mock_client.completions.create.return_value = mock_completion_response
        mock_client.embeddings.create.return_value = mock_embedding_response

        # Mock OpenAI class
        mock.OpenAI.return_value = mock_client

        yield mock, mock_client


# =================================================================
# OpenAIChat Tests
# =================================================================


def test_openai_chat_basic(mock_openai, types):
    """Test basic chat completion."""
    from quiver.connectors import OpenAIChat

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]

    # Create chat morphism
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize: {text}",
        dom=Text,
        cod=Summary,
        model="gpt-4",
    )

    # Execute
    result = execute(summarize, "Long text to summarize...")

    # Verify
    assert result == "This is a summary."

    # Verify API was called correctly
    mock_client.chat.completions.create.assert_called_once()
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["model"] == "gpt-4"


def test_openai_chat_with_system_prompt(mock_openai, types):
    """Test chat completion with system prompt."""
    from quiver.connectors import OpenAIChat

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]

    # Create chat morphism with system prompt
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize: {text}",
        dom=Text,
        cod=Summary,
        system_prompt="You are a helpful summarization assistant.",
    )

    # Execute
    result = execute(summarize, "Text to summarize...")

    # Verify system prompt was included
    call_args = mock_client.chat.completions.create.call_args
    messages = call_args[1]["messages"]
    assert len(messages) == 2  # system + user
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"


def test_openai_chat_dict_input(mock_openai, types):
    """Test chat completion with dict input."""
    from quiver.connectors import OpenAIChat

    mock_ai, mock_client = mock_openai
    Params = types["Params"]
    Summary = types["Summary"]

    # Create chat morphism
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize {document_type}: {text}",
        dom=Params,
        cod=Summary,
    )

    # Execute with dict
    result = execute(summarize, {"document_type": "article", "text": "Long article..."})

    # Verify
    assert result == "This is a summary."

    # Verify prompt was formatted correctly
    call_args = mock_client.chat.completions.create.call_args
    user_message = call_args[1]["messages"][-1]["content"]
    assert "article" in user_message


def test_openai_chat_temperature(mock_openai, types):
    """Test chat completion with custom temperature."""
    from quiver.connectors import OpenAIChat

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]

    # Create chat morphism with low temperature
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize: {text}",
        dom=Text,
        cod=Summary,
        temperature=0.1,
    )

    # Execute
    result = execute(summarize, "Text...")

    # Verify temperature was passed
    call_args = mock_client.chat.completions.create.call_args
    assert call_args[1]["temperature"] == 0.1


# =================================================================
# OpenAICompletion Tests
# =================================================================


def test_openai_completion_basic(mock_openai, types):
    """Test basic text completion."""
    from quiver.connectors import OpenAICompletion

    mock_ai, mock_client = mock_openai
    Params = types["Params"]
    Text = types["Text"]

    # Create completion morphism
    generate = OpenAICompletion(
        name="generate",
        api_key="test-key",
        prompt_template="Write a story about {topic}",
        dom=Params,
        cod=Text,
    )

    # Execute with dict that matches template
    result = execute(generate, {"topic": "dragons"})

    # Verify
    assert result == "Generated text."

    # Verify API was called
    mock_client.completions.create.assert_called_once()


# =================================================================
# OpenAIEmbedding Tests
# =================================================================


def test_openai_embedding_basic(mock_openai, types):
    """Test basic embedding generation."""
    from quiver.connectors import OpenAIEmbedding

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Embedding = types["Embedding"]

    # Create embedding morphism
    embed = OpenAIEmbedding(
        name="embed",
        api_key="test-key",
        dom=Text,
        cod=Embedding,
    )

    # Execute
    result = execute(embed, "Hello world")

    # Verify
    assert result == [0.1, 0.2, 0.3]

    # Verify API was called
    mock_client.embeddings.create.assert_called_once()


def test_openai_embedding_dict_input(mock_openai, types):
    """Test embedding with dict input."""
    from quiver.connectors import OpenAIEmbedding

    mock_ai, mock_client = mock_openai
    Params = types["Params"]
    Embedding = types["Embedding"]

    # Create embedding morphism
    embed = OpenAIEmbedding(
        name="embed",
        api_key="test-key",
        dom=Params,
        cod=Embedding,
    )

    # Execute with dict
    result = execute(embed, {"text": "Hello world"})

    # Verify
    assert result == [0.1, 0.2, 0.3]


# =================================================================
# OpenAI Factory Tests
# =================================================================


def test_openai_factory(mock_openai, types):
    """Test OpenAI factory class."""
    from quiver.connectors.openai import OpenAI

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]
    Embedding = types["Embedding"]

    # Create OpenAI connector
    ai = OpenAI(api_key="test-key")

    # Create morphisms using factory
    chat = ai.chat("Summarize: {text}", dom=Text, cod=Summary)
    completion = ai.completion("Write: {topic}", dom=Text, cod=Text)
    embedding = ai.embedding(dom=Text, cod=Embedding)

    # Verify morphisms were created correctly
    assert chat.api_key == "test-key"
    assert completion.api_key == "test-key"
    assert embedding.api_key == "test-key"


# =================================================================
# Error Handling Tests
# =================================================================


def test_openai_chat_error_handling(mock_openai, types):
    """Test error handling in chat completion."""
    from quiver.connectors import OpenAIChat, OpenAIError

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]

    # Create actual exception class
    class MockOpenAIError(Exception):
        pass

    # Setup mock to raise error
    mock_ai.OpenAIError = MockOpenAIError
    mock_client.chat.completions.create.side_effect = MockOpenAIError("API error")

    # Create chat morphism
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize: {text}",
        dom=Text,
        cod=Summary,
    )

    # Execute should raise OpenAIError
    with pytest.raises(OpenAIError, match="OpenAI API call failed"):
        execute(summarize, "Text...")


def test_openai_missing_dependency():
    """Test error when openai is not installed."""
    # This test checks the import guard
    with patch("quiver.connectors.openai.openai", None):
        from quiver.connectors.openai import OpenAIError, OpenAI

        with pytest.raises(OpenAIError, match="openai is not installed"):
            OpenAI(api_key="test-key")


# =================================================================
# Integration Tests
# =================================================================


def test_openai_composition(mock_openai, types):
    """Test composing OpenAI morphisms with other morphisms."""
    from quiver.connectors import OpenAIChat
    from quiver.morphisms import Transform

    mock_ai, mock_client = mock_openai
    Text = types["Text"]
    Summary = types["Summary"]

    # Create chat morphism
    summarize = OpenAIChat(
        name="summarize",
        api_key="test-key",
        prompt_template="Summarize: {text}",
        dom=Text,
        cod=Summary,
    )

    # Create transform to uppercase
    class Uppercase(Transform):
        def __init__(self):
            super().__init__(name="uppercase", dom=Summary, cod=Summary)

        def execute_impl(self, data):
            return data.upper()

    uppercase = Uppercase()

    # Compose
    pipeline = summarize >> uppercase

    # Execute
    result = execute(pipeline, "Text to summarize...")

    # Verify
    assert result == "THIS IS A SUMMARY."
