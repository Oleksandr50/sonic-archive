from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.const import EntityCategory
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Metric(entry, k) for k in ["version", "count"])


class Metric(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry, key):
        super().__init__(entry.runtime_data)
        self.key = self._attr_translation_key = key
        self._attr_unique_id = entry.entry_id + "_" + key
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Sonic Archive",
        }

    @property
    def available(self):
        return self.key == "online" or super().available

    @property
    def native_value(self):
        if self.key == "online":
            return self.coordinator.last_update_success
        if self.key == "version":
            return self.coordinator.caps["version"]
        return self.coordinator.data[self.key]
