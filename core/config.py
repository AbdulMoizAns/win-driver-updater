"""
Configuration and Exclusion Management Module
Manages application settings and ignored/excluded drivers list.
"""

import os
import json
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages persistent application configuration and driver ignore list."""

    CONFIG_FILE = os.path.join(
        os.path.expanduser("~"),
        ".windriverupdater_config.json"
    )

    def __init__(self):
        self.config: Dict[str, Any] = {
            "ignored_devices": [],
            "auto_backup_before_update": True,
            "create_restore_point": True,
            "theme": "dark",
            "check_signatures": True
        }
        self.load_config()

    def load_config(self):
        if os.path.exists(self.CONFIG_FILE):
            try:
                with open(self.CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.config.update(data)
            except Exception as e:
                logger.warning(f"Could not load config: {e}")

    def save_config(self):
        try:
            with open(self.CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save config: {e}")

    def is_ignored(self, instance_id: str) -> bool:
        return instance_id in self.config.get("ignored_devices", [])

    def toggle_ignore(self, instance_id: str) -> bool:
        """Toggles ignored status for an instance ID. Returns True if now ignored, False if unignored."""
        ignored = self.config.get("ignored_devices", [])
        if instance_id in ignored:
            ignored.remove(instance_id)
            status = False
        else:
            ignored.append(instance_id)
            status = True
        self.config["ignored_devices"] = ignored
        self.save_config()
        return status

    def get_ignored_ids(self) -> List[str]:
        return self.config.get("ignored_devices", [])
