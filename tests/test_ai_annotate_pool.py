"""Model label normalization for the annotation pass."""

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ai_annotate_pool import annotate_one


def test_constraint_id_prefix_is_removed() -> None:
    class Client:
        model = "fake"

        async def generate_json(self, _prompt):
            return SimpleNamespace(ok=True, output={
                "topical_grade": 2,
                "states": [{"constraint_id": "id=target_pasa", "state": "UNKNOWN"}],
            })

    item = {"pair_id": "p", "query_id": "q", "constraints": [
        {"id": "target_pasa", "kind": "positive", "text": "find PaSa"},
    ]}
    result = asyncio.run(annotate_one(Client(), item))
    assert result["states"][0]["constraint_id"] == "target_pasa"
