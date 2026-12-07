# coding: utf-8
"""
runtime/plugins/manager.py
Layer 6 — PluginManager.
The runtime owns plugin instances.
Plugins own only their internal business logic and resources.
PluginManager is the single authority for:
    - Plugin registration (metadata only)
    - Lazy instantiation (on first use)
    - Lifecycle state tracking
    - Health monitoring
    - Resource cleanup
    - Optional MCPClientManager coordination (T-MCP-04 / ADR-0004)
"""
from __future__ import annotations
import logging
from typing import Any, Callable, Dict, List, Optional
from backend.runtime.plugins.lifecycle import PluginLifecycle, PluginState

log = logging.getLogger(__name__)


class PluginManager:
    """
    Central plugin lifecycle manager.
    The runtime owns all PluginLifecycle records.
    Plugins are instantiated lazily — only when first needed.
    Optionally coordinates with MCPClientManager for unified status
    and shutdown without conflating native plugins with MCP servers.
    """

    def __init__(self, mcp_manager: Optional[Any] = None) -> None:
        self._records: Dict[str, PluginLifecycle] = {}
        self._factories: Dict[str, Callable[[], Any]] = {}
        self._mcp_manager: Optional[Any] = mcp_manager
        log.debug("[PluginManager] Initialised")

    # ------------------------------------------------------------------
    # MCP Manager attachment (ADR-0004)
    # ------------------------------------------------------------------
    def attach_mcp_manager(self, mcp_manager: Any) -> None:
        """Attach an MCPClientManager for coordinated lifecycle reporting."""
        self._mcp_manager = mcp_manager
        log.info("[PluginManager] MCPClientManager attached")

    @property
    def mcp_manager(self) -> Optional[Any]:
        """Return the attached MCPClientManager, if any."""
        return self._mcp_manager

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register(
        self,
        name:    str,
        version: str,
        factory: Callable[[], Any],
    ) -> None:
        if name in self._records:
            log.warning("[PluginManager] Plugin '%s' already registered.", name)
            return
        record = PluginLifecycle(name=name, version=version)
        self._records[name]   = record
        self._factories[name] = factory
        log.info(
            "[PluginManager] Registered '%s' v%s (state=REGISTERED)",
            name,
            version,
        )

    # ------------------------------------------------------------------
    # Lazy loading
    # ------------------------------------------------------------------
    def get(self, name: str) -> Optional[Any]:
        record = self._records.get(name)
        if record is None:
            log.warning("[PluginManager] Plugin '%s' not registered.", name)
            return None
        if record.is_available and record.is_loaded:
            return record.plugin_instance
        if record.state == PluginState.FAILED:
            log.warning(
                "[PluginManager] Plugin '%s' is in FAILED state. Error: %s",
                name,
                record.error,
            )
            return None
        return self._load(name, record)

    def _load(self, name: str, record: PluginLifecycle) -> Optional[Any]:
        factory = self._factories.get(name)
        if factory is None:
            record.mark_failed("No factory registered.")
            return None
        record.transition(PluginState.LOADING)
        log.info("[PluginManager] Loading '%s'...", name)
        try:
            instance = factory()
        except Exception as exc:
            error = f"Instantiation failed: {exc}"
            log.error("[PluginManager] '%s' load error: %s", name, error)
            record.mark_failed(error)
            return None
        try:
            healthy = instance.health_check()
        except Exception as exc:
            healthy = False
            log.warning(
                "[PluginManager] '%s' health_check raised: %s", name, exc
            )
        if not healthy:
            error = "health_check() returned False"
            log.warning("[PluginManager] '%s' failed health check.", name)
            record.mark_failed(error)
            return None
        record.mark_loaded(instance)
        log.info(
            "[PluginManager] '%s' ready | state=%s",
            name,
            record.state.name,
        )
        return instance

    # ------------------------------------------------------------------
    # Lifecycle control
    # ------------------------------------------------------------------
    def unload(self, name: str) -> None:
        record = self._records.get(name)
        if record is None:
            log.warning("[PluginManager] Cannot unload unknown plugin '%s'.", name)
            return
        if record.plugin_instance is not None:
            try:
                if hasattr(record.plugin_instance, "shutdown"):
                    record.plugin_instance.shutdown()
                    log.debug("[PluginManager] '%s' shutdown() called.", name)
            except Exception as exc:
                log.warning(
                    "[PluginManager] '%s' shutdown() raised: %s", name, exc
                )
        record.mark_unloaded()
        log.info("[PluginManager] '%s' unloaded.", name)

    async def shutdown_all(self) -> None:
        """
        Unload all native plugins and disconnect all MCP servers if attached.
        """
        for name in list(self._records.keys()):
            self.unload(name)
        if self._mcp_manager is not None:
            await self._mcp_manager.disconnect_all()
        log.info("[PluginManager] All native plugins and MCP servers shut down.")

    def mark_busy(self, name: str) -> None:
        record = self._records.get(name)
        if record:
            record.mark_execution_start()

    def mark_idle(self, name: str) -> None:
        record = self._records.get(name)
        if record:
            record.mark_execution_end()

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------
    def state(self, name: str) -> Optional[PluginState]:
        record = self._records.get(name)
        return record.state if record else None

    def is_available(self, name: str) -> bool:
        record = self._records.get(name)
        return record.is_available if record else False

    def list_all(self) -> List[Dict]:
        return [r.to_dict() for r in self._records.values()]

    def unified_status(self) -> Dict[str, Any]:
        """
        Return unified status across native plugins and MCP servers (ADR-0004).
        """
        mcp_status = (
            self._mcp_manager.status() if self._mcp_manager is not None else {}
        )
        return {
            "native_plugins": self.list_all(),
            "mcp_servers": mcp_status,
        }

    def names(self) -> List[str]:
        return list(self._records.keys())
