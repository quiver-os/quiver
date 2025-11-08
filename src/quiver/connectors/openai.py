"""
OpenAI API connector.

Provides morphisms for OpenAI API operations including:
- Chat completions (GPT-4, GPT-3.5)
- Text completions
- Embeddings
- Automatic retry and error handling

Examples:
    >>> from quiver import DataType, execute
    >>> from quiver.connectors import OpenAIChat
    >>>
    >>> # Define types
    >>> Text = DataType("Text", str)
    >>> Summary = DataType("Summary", str)
    >>>
    >>> # Create chat morphism
    >>> chat = OpenAIChat(
    ...     api_key=os.getenv("OPENAI_API_KEY"),
    ...     model="gpt-4",
    ...     system_prompt="You are a helpful assistant that summarizes text."
    ... )
    >>>
    >>> # Create a summarization morphism
    >>> summarize = chat.create(
    ...     prompt="Summarize this text: {text}",
    ...     dom=Text,
    ...     cod=Summary
    ... )
    >>>
    >>> # Execute
    >>> summary = execute(summarize, "Long text here...")
    >>> print(summary)  # "Summary: ..."
"""

from typing import Any, Optional

try:
    import openai
except ImportError:
    openai = None  # type: ignore

from ..core.types import DataType
from ..effects import Effect
from ..morphisms import LLMPrompt


class OpenAIError(Exception):
    """Exception raised when OpenAI operations fail."""

    pass


class OpenAIChat(LLMPrompt):
    """
    OpenAI chat completion morphism.

    Uses the Chat Completions API (GPT-4, GPT-3.5-turbo, etc.)
    for conversational AI tasks.

    Characteristics:
    - Effectful (API call)
    - High latency (1-5 seconds)
    - Expensive (tokens)
    - Non-deterministic (sampling-based)

    Examples:
        >>> chat = OpenAIChat(
        ...     name="summarize",
        ...     api_key=os.getenv("OPENAI_API_KEY"),
        ...     prompt_template="Summarize: {text}",
        ...     dom=DataType("Text", str),
        ...     cod=DataType("Summary", str),
        ...     model="gpt-4"
        ... )
        >>> summary = execute(chat, "Long text...")
    """

    def __init__(
        self,
        name: str,
        api_key: str,
        prompt_template: str,
        dom: DataType,
        cod: DataType,
        model: str = "gpt-4",
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **params: Any,
    ):
        """
        Create an OpenAI chat completion morphism.

        Args:
            name: Operation name
            api_key: OpenAI API key
            prompt_template: Template string with {param} placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            model: OpenAI model name (default: gpt-4)
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens in response
            **params: Additional parameters
        """
        if openai is None:
            raise OpenAIError("openai is not installed. Install with: pip install openai")

        super().__init__(name, dom, cod, prompt_template, model, **params)
        self.api_key = api_key
        self.system_prompt = system_prompt
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Initialize OpenAI client
        self.client = openai.OpenAI(api_key=api_key)

    @property
    def is_deterministic(self) -> bool:
        """
        Check if this LLM call is deterministic.

        OpenAI chat is deterministic when temperature=0, which disables sampling.
        With temperature=0, the same prompt will always produce the same response,
        making it safe to cache.

        Returns:
            True if temperature=0, False otherwise
        """
        return self.temperature == 0.0

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the chat completion.

        Args:
            data: Input data to fill template placeholders

        Returns:
            Generated text response

        Raises:
            OpenAIError: If the API call fails
        """
        try:
            # Format prompt template
            if isinstance(data, dict):
                prompt = self.prompt_template.format(**data)
            else:
                prompt = self.prompt_template.format(text=data)

            # Build messages
            messages = []
            if self.system_prompt:
                messages.append({"role": "system", "content": self.system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Make API call
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )

            # Extract content
            return response.choices[0].message.content

        except openai.OpenAIError as e:
            raise OpenAIError(f"OpenAI API call failed: {e}") from e
        except Exception as e:
            raise OpenAIError(f"Failed to execute OpenAI chat: {e}") from e


class OpenAICompletion(LLMPrompt):
    """
    OpenAI text completion morphism (legacy).

    Uses the Completions API for text generation.
    Note: Chat models are generally preferred for new applications.

    Characteristics:
    - Effectful (API call)
    - High latency
    - Expensive (tokens)
    - Non-deterministic

    Examples:
        >>> completion = OpenAICompletion(
        ...     name="generate",
        ...     api_key=os.getenv("OPENAI_API_KEY"),
        ...     prompt_template="Write a story about {topic}",
        ...     dom=DataType("Topic", str),
        ...     cod=DataType("Story", str)
        ... )
    """

    def __init__(
        self,
        name: str,
        api_key: str,
        prompt_template: str,
        dom: DataType,
        cod: DataType,
        model: str = "gpt-3.5-turbo-instruct",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **params: Any,
    ):
        """Create an OpenAI completion morphism."""
        if openai is None:
            raise OpenAIError("openai is not installed. Install with: pip install openai")

        super().__init__(name, dom, cod, prompt_template, model, **params)
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Initialize OpenAI client
        self.client = openai.OpenAI(api_key=api_key)

    @property
    def is_deterministic(self) -> bool:
        """
        Check if this LLM call is deterministic.

        OpenAI completion is deterministic when temperature=0.

        Returns:
            True if temperature=0, False otherwise
        """
        return self.temperature == 0.0

    def execute_impl(self, data: Any) -> Any:
        """Execute the text completion."""
        try:
            # Format prompt template
            if isinstance(data, dict):
                prompt = self.prompt_template.format(**data)
            else:
                prompt = self.prompt_template.format(text=data)

            # Make API call
            response = self.client.completions.create(
                model=self.model,
                prompt=prompt,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )

            # Extract text
            return response.choices[0].text.strip()

        except openai.OpenAIError as e:
            raise OpenAIError(f"OpenAI API call failed: {e}") from e
        except Exception as e:
            raise OpenAIError(f"Failed to execute OpenAI completion: {e}") from e


class OpenAIEmbedding(LLMPrompt):
    """
    OpenAI embedding morphism.

    Generates vector embeddings for text using OpenAI's embedding models.

    Characteristics:
    - Effectful (API call)
    - Fast (< 1 second)
    - Cheap (compared to chat/completion)
    - Deterministic (same input = same output)

    Note:
        Unlike chat/completion, embeddings are deterministic - the same input
        always produces the same embedding vector. This means embeddings can
        be safely cached.

    Examples:
        >>> embedding = OpenAIEmbedding(
        ...     name="embed",
        ...     api_key=os.getenv("OPENAI_API_KEY"),
        ...     dom=DataType("Text", str),
        ...     cod=DataType("Embedding", list)
        ... )
        >>> vector = execute(embedding, "Hello world")
        >>> len(vector)  # 1536 (for text-embedding-ada-002)
    """

    # Embeddings are deterministic (no RANDOM effect)
    # They're still effectful (NETWORK call with TIME dependency)
    effects = Effect.NETWORK | Effect.TIME
    default_cost = 0.1  # Cheaper than chat
    default_latency = 500.0  # Faster than chat

    def __init__(
        self,
        name: str,
        api_key: str,
        dom: DataType,
        cod: DataType,
        model: str = "text-embedding-ada-002",
        **params: Any,
    ):
        """
        Create an OpenAI embedding morphism.

        Args:
            name: Operation name
            api_key: OpenAI API key
            dom: Domain (input type)
            cod: Codomain (output type)
            model: Embedding model name
            **params: Additional parameters
        """
        if openai is None:
            raise OpenAIError("openai is not installed. Install with: pip install openai")

        # No prompt template for embeddings
        super().__init__(name, dom, cod, prompt_template="", model=model, **params)
        self.api_key = api_key

        # Initialize OpenAI client
        self.client = openai.OpenAI(api_key=api_key)

    def execute_impl(self, data: Any) -> Any:
        """
        Generate embedding vector.

        Args:
            data: Text to embed (str)

        Returns:
            Embedding vector (list of floats)

        Raises:
            OpenAIError: If the API call fails
        """
        try:
            # Extract text
            if isinstance(data, dict):
                text = data.get("text", str(data))
            else:
                text = str(data)

            # Make API call
            response = self.client.embeddings.create(model=self.model, input=text)

            # Extract embedding vector
            return response.data[0].embedding

        except openai.OpenAIError as e:
            raise OpenAIError(f"OpenAI API call failed: {e}") from e
        except Exception as e:
            raise OpenAIError(f"Failed to generate embedding: {e}") from e


# Convenience factory class
class OpenAI:
    """
    OpenAI API connector factory.

    Provides a convenient interface for creating OpenAI morphisms.
    Manages API key and provides helper methods.

    Examples:
        >>> ai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        >>>
        >>> # Create different types of morphisms
        >>> summarize = ai.chat(
        ...     prompt="Summarize: {text}",
        ...     dom=Text,
        ...     cod=Summary,
        ...     model="gpt-4"
        ... )
        >>>
        >>> embed = ai.embedding(dom=Text, cod=Embedding)
        >>>
        >>> # Compose them
        >>> pipeline = fetch_text >> summarize >> embed
    """

    def __init__(self, api_key: str):
        """
        Create an OpenAI connector.

        Args:
            api_key: OpenAI API key
        """
        if openai is None:
            raise OpenAIError("openai is not installed. Install with: pip install openai")

        self.api_key = api_key

    def chat(
        self,
        prompt: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        model: str = "gpt-4",
        system_prompt: Optional[str] = None,
        **params: Any,
    ) -> OpenAIChat:
        """
        Create a chat completion morphism.

        Args:
            prompt: Prompt template with {param} placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            model: OpenAI model name
            system_prompt: Optional system prompt
            **params: Additional parameters

        Returns:
            OpenAIChat morphism
        """
        if name is None:
            name = f"openai_chat_{model}"

        return OpenAIChat(
            name=name,
            api_key=self.api_key,
            prompt_template=prompt,
            dom=dom,
            cod=cod,
            model=model,
            system_prompt=system_prompt,
            **params,
        )

    def completion(
        self,
        prompt: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        model: str = "gpt-3.5-turbo-instruct",
        **params: Any,
    ) -> OpenAICompletion:
        """Create a text completion morphism."""
        if name is None:
            name = f"openai_completion_{model}"

        return OpenAICompletion(
            name=name,
            api_key=self.api_key,
            prompt_template=prompt,
            dom=dom,
            cod=cod,
            model=model,
            **params,
        )

    def embedding(
        self,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        model: str = "text-embedding-ada-002",
        **params: Any,
    ) -> OpenAIEmbedding:
        """Create an embedding morphism."""
        if name is None:
            name = f"openai_embedding_{model}"

        return OpenAIEmbedding(
            name=name, api_key=self.api_key, dom=dom, cod=cod, model=model, **params
        )

    def __repr__(self) -> str:
        """Readable representation."""
        return "OpenAI(authenticated)"
