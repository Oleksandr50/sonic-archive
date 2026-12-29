async def async_get_config_entry_diagnostics(hass, entry):
    s = entry.runtime_data
    return {
        "version": s.caps["version"],
        "scopes": s.caps["scopes"],
        "available": s.last_update_success,
        "status": {k: s.data[k] for k in ("scanning", "count", "degraded")},
    }
