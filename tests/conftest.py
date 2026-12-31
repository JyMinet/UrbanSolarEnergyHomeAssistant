"""Pytest configuration for Urban Solar tests."""

import sys
from pathlib import Path
from types import SimpleNamespace

import aiohttp
import pytest

# Add the project root to the Python path so we can import custom_components
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# This allows importing from custom_components.urban_solar_energy


class CompatibleMockResponse(aiohttp.ClientResponse):
    """Adapt aioresponses 0.7.9's fake response to aiohttp 3.14's signature."""

    def __init__(self, *args, **kwargs):
        """The mock has no transport writer; production aiohttp is untouched."""
        kwargs.setdefault("stream_writer", SimpleNamespace(output_size=0))
        super().__init__(*args, **kwargs)


@pytest.fixture(autouse=True)
def compatible_mock_responses(monkeypatch):
    """Change only the response factory inside the HTTP mocking library."""
    monkeypatch.setattr("aioresponses.core.ClientResponse", CompatibleMockResponse)
