"""
Keystore module for managing API keys by session ID.

This module provides a simple in-memory keystore for storing and retrieving API keys
associated with session IDs. It can be extended to use a persistent storage solution
if needed.
"""

import threading
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class SessionRuntime:
    """Compiled workflow objects bound to one opaque browser session."""

    graph_app: Any
    inner_agent_app: Any


class KeyStore:
    """
    A thread-safe in-memory store for API keys indexed by session ID.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls) -> "KeyStore":
        """Singleton pattern to ensure only one keystore instance exists."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(KeyStore, cls).__new__(cls)
                cls._instance._keys = {}  # Initialize the keys dictionary
                cls._instance._generations = {}
                cls._instance._runtimes = {}
        return cls._instance

    def __init__(self) -> None:
        """Initialize the keystore if it hasn't been initialized yet."""
        if not hasattr(self, "_keys"):
            self._keys: Dict[str, str] = {}
        if not hasattr(self, "_generations"):
            self._generations: Dict[str, int] = {}
        if not hasattr(self, "_runtimes"):
            self._runtimes: Dict[str, SessionRuntime] = {}

    def set_key(self, session_id: str, api_key: str) -> tuple[int, bool]:
        """
        Store an API key for a session ID.

        Args:
            session_id: The session ID to associate with the API key
            api_key: The API key to store

        Returns:
            The current key generation and whether the key changed.
        """
        with self._lock:
            changed = self._keys.get(session_id) != api_key
            self._keys[session_id] = api_key
            if changed:
                self._generations[session_id] = (
                    self._generations.get(session_id, 0) + 1
                )
                self._runtimes.pop(session_id, None)
            return self._generations.get(session_id, 0), changed

    def get_key(self, session_id: str) -> Optional[str]:
        """
        Retrieve an API key for a session ID.

        Args:
            session_id: The session ID to retrieve the API key for

        Returns:
            The API key associated with the session ID, or None if not found
        """
        with self._lock:
            return self._keys.get(session_id)

    def delete_key(self, session_id: str) -> bool:
        """
        Delete an API key for a session ID.

        Args:
            session_id: The session ID to delete the API key for

        Returns:
            True if the key was deleted, False if the session ID was not found
        """
        with self._lock:
            if session_id in self._keys:
                del self._keys[session_id]
                self._generations.pop(session_id, None)
                self._runtimes.pop(session_id, None)
                return True
            return False

    def set_runtime(
        self,
        session_id: str,
        generation: int,
        graph_app: Any,
        inner_agent_app: Any,
    ) -> bool:
        """Store a compiled runtime only if its API key is still current."""
        with self._lock:
            if self._generations.get(session_id) != generation:
                return False
            self._runtimes[session_id] = SessionRuntime(
                graph_app=graph_app,
                inner_agent_app=inner_agent_app,
            )
            return True

    def get_runtime(self, session_id: str) -> Optional[SessionRuntime]:
        """Return the workflow compiled for exactly this session."""
        with self._lock:
            return self._runtimes.get(session_id)

    def has_key(self, session_id: str) -> bool:
        """
        Check if a session ID has an associated API key.

        Args:
            session_id: The session ID to check

        Returns:
            True if the session ID has an associated API key, False otherwise
        """
        with self._lock:
            return session_id in self._keys

    def clear(self) -> None:
        """Clear all keys from the keystore."""
        with self._lock:
            self._keys.clear()
            self._generations.clear()
            self._runtimes.clear()

# Create a singleton instance
keystore = KeyStore()
