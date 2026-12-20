"""Rule table: the only source of legal wording."""

from records_agent.rules.load import (
    load_denial_grounds,
    load_rule_rows,
    load_rule_tables,
)
from records_agent.rules.models import DenialGround, RuleRow, RuleType
from records_agent.rules.wording import (
    check_ground_ids,
    check_related_row_ids,
    cited_text,
    rows_to_cite,
)

__all__ = [
    "DenialGround",
    "RuleRow",
    "RuleType",
    "check_ground_ids",
    "check_related_row_ids",
    "cited_text",
    "load_denial_grounds",
    "load_rule_rows",
    "load_rule_tables",
    "rows_to_cite",
]
