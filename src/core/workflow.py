"""
Base classes for workflows and agents.
Provides abstract interfaces for creating new workflows.
"""

from abc import ABC, abstractmethod
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel


class BaseWorkflow[StateT: BaseModel, InputT: BaseModel, OutputT: BaseModel](ABC):
    """
    Abstract base class for all workflows.

    To create a new workflow:
    1. Define State, Input, Output models
    2. Inherit from BaseWorkflow
    3. Implement build_graph() method
    4. Implement run() method
    """

    def __init__(self) -> None:
        self._graph: CompiledStateGraph | None = None

    @property
    def graph(self) -> CompiledStateGraph:
        """Lazily build and return the compiled graph."""
        if self._graph is None:
            self._graph = self.build_graph()
        return self._graph

    @abstractmethod
    def build_graph(self) -> CompiledStateGraph:
        """Build and compile the workflow graph."""
        ...

    @abstractmethod
    async def run(self, input_data: InputT) -> OutputT:
        """Execute the workflow with given input."""
        ...

    def get_graph_visualization(self) -> str:
        """Get ASCII visualization of the graph."""
        return self.graph.get_graph().draw_ascii()


class WorkflowRegistry:
    """Registry for managing workflow instances."""

    _workflows: dict[str, BaseWorkflow[Any, Any, Any]] = {}

    @classmethod
    def register(cls, name: str, workflow: BaseWorkflow[Any, Any, Any]) -> None:
        """Register a workflow instance."""
        cls._workflows[name] = workflow

    @classmethod
    def get(cls, name: str) -> BaseWorkflow[Any, Any, Any] | None:
        """Get a registered workflow by name."""
        return cls._workflows.get(name)

    @classmethod
    def list_workflows(cls) -> list[str]:
        """List all registered workflow names."""
        return list(cls._workflows.keys())

    @classmethod
    def unregister(cls, name: str) -> None:
        """Unregister a workflow."""
        cls._workflows.pop(name, None)
