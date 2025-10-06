import json
from typing import Dict, Any, List

class TDMClient:
    """Mock client that simulates interactions with a TDM system."""

    def __init__(self, api_key: str):
        if not api_key:
            # keep behavior similar to your screenshot
            raise ValueError("TDM API key is required (use any non-empty string for the mock)")
        print("Mock TDMClient initialized.")

    def get_environment_status(self, env_name: str) -> str:
        print(f"--- MOCK TDM: Getting status for environment '{env_name}' ---")
        return json.dumps({"environment": env_name, "status": "Ready", "utilization": 0.23})

    def find_test_data(self, entity: str, query: Dict[str, Any]) -> str:
        print(f"--- MOCK TDM: Searching for '{entity}' with query {query} ---")
        mock_response: List[Dict[str, Any]] = [
            {"id": 123, "entity": entity, "status": "active"},
            {"id": 456, "entity": entity, "status": "active"},
        ]
        return json.dumps(mock_response)

    def create_test_data(self, entity: str, count: int) -> str:
        print(f"--- MOCK TDM: Creating {count} new records for '{entity}' ---")
        return json.dumps({"status": "success", "records_created": count})
