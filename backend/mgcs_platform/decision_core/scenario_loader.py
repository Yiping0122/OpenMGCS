"""YAML Scenario Loader — loads version-controlled decision profiles."""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from .models import ScenarioConfig

logger = logging.getLogger(__name__)


class ScenarioLoader:
    def __init__(self, profiles_dir: Optional[str] = None):
        if profiles_dir is None:
            project_root = Path(__file__).parent.parent.parent
            profiles_dir = project_root / "decision_profiles"
        self.profiles_dir = Path(profiles_dir)
        self._scenarios: Dict[str, ScenarioConfig] = {}
        self._library: Dict = {}

    def load_library(self) -> Dict:
        library_path = self.profiles_dir / "scenario_library.yaml"
        if not library_path.exists():
            logger.warning("scenario_library.yaml not found, scanning directory")
            return self._build_from_files()
        with open(library_path, "r", encoding="utf-8") as f:
            self._library = yaml.safe_load(f)
        return self._library

    def _build_from_files(self) -> Dict:
        scenarios = []
        for fpath in sorted(self.profiles_dir.glob("scenario_*.yaml")):
            if "library" in fpath.name: continue
            with open(fpath, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if data and "scenario_id" in data:
                scenarios.append({"scenario_id": data["scenario_id"],
                                  "display_name": data.get("scenario_display_name", data["scenario_id"]),
                                  "file": fpath.name})
        self._library = {"scenarios": scenarios}
        return self._library

    def load_scenario(self, scenario_id: str) -> ScenarioConfig:
        if scenario_id in self._scenarios: return self._scenarios[scenario_id]
        if not self._library: self.load_library()
        scenario_file = None
        for s in self._library.get("scenarios", []):
            if s["scenario_id"] == scenario_id:
                scenario_file = s.get("file", f"scenario_{scenario_id}.yaml"); break
        if not scenario_file: scenario_file = f"scenario_{scenario_id}.yaml"
        file_path = self.profiles_dir / scenario_file
        if not file_path.exists(): raise FileNotFoundError(f"Scenario file not found: {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        config = ScenarioConfig.model_validate(data)
        self._scenarios[scenario_id] = config
        return config

    def load_all(self) -> Dict[str, ScenarioConfig]:
        if not self._library: self.load_library()
        for s in self._library.get("scenarios", []):
            sid = s["scenario_id"]
            if sid not in self._scenarios:
                try: self.load_scenario(sid)
                except Exception as e: logger.error(f"Failed to load {sid}: {e}")
        return self._scenarios

    def get_ids(self) -> List[str]:
        if not self._library: self.load_library()
        return [s["scenario_id"] for s in self._library.get("scenarios", [])]

    def get_display_names(self) -> Dict[str, str]:
        if not self._library: self.load_library()
        return {s["scenario_id"]: s.get("display_name", s["scenario_id"]) for s in self._library.get("scenarios", [])}
