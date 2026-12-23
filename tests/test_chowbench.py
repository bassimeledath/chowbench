"""The renamed API and historical entry points share the same simulator."""

import chowbench
import kitchenrush
from chowbench.engine import ChowBenchEngine
from kitchenrush.engine import KitchenRushEngine


def test_legacy_api_is_an_alias():
    assert kitchenrush is chowbench
    assert ChowBenchEngine is KitchenRushEngine
    assert kitchenrush.register_adapter is chowbench.register_adapter


def test_legacy_v4_import_preserves_type_identity():
    from chowbench.v4.schema import ToolCall
    from kitchenrush.v4.schema import ToolCall as LegacyToolCall

    assert LegacyToolCall is ToolCall
