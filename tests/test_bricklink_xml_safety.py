from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from defusedxml import EntitiesForbidden

PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMPORT_SCRIPT = PROJECT_ROOT / "providers" / "bricklink" / "import_wanted_list.py"


def load_importer() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bricklink_wanted_list_safety", IMPORT_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_valid_wanted_list_xml_parses(tmp_path: Path) -> None:
    xml_path = tmp_path / "wanted-list.xml"
    xml_path.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<INVENTORY>
  <ITEM>
    <ITEMTYPE>P</ITEMTYPE>
    <ITEMID>3001</ITEMID>
    <COLOR>1</COLOR>
    <MINQTY>2</MINQTY>
    <CONDITION>N</CONDITION>
  </ITEM>
</INVENTORY>
""",
        encoding="utf-8",
    )

    normalized = load_importer().normalize_wanted_list(xml_path)

    assert normalized["summary"]["item_count"] == 1
    assert normalized["items"][0]["item_id"] == "3001"


def test_entity_expansion_is_rejected(tmp_path: Path) -> None:
    xml_path = tmp_path / "entity-expansion.xml"
    xml_path.write_text(
        """<?xml version="1.0"?>
<!DOCTYPE x [<!ENTITY a "expanded">]>
<INVENTORY>
  <ITEM>
    <ITEMTYPE>P</ITEMTYPE>
    <ITEMID>&a;</ITEMID>
  </ITEM>
</INVENTORY>
""",
        encoding="utf-8",
    )

    with pytest.raises(EntitiesForbidden):
        load_importer().normalize_wanted_list(xml_path)
