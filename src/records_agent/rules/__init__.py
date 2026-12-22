"""Rule table: the only source of legal wording."""

from records_agent.rules.load import (
    load_denial_grounds,
    load_rule_rows,
    load_rule_tables,
)
from records_agent.rules.models import DenialGround, RuleRow, RuleType
from records_agent.rules.wording import (
    ShownGround,
    ShownRule,
    check_ground_ids,
    check_related_row_ids,
    cited_text,
    grounds_shown,
    rows_to_cite,
    rows_to_review,
    rules_shown,
)

__all__ = [
    "DenialGround",
    "RuleRow",
    "RuleType",
    "ShownGround",
    "ShownRule",
    "check_ground_ids",
    "check_related_row_ids",
    "cited_text",
    "grounds_shown",
    "load_denial_grounds",
    "load_rule_rows",
    "load_rule_tables",
    "rows_to_cite",
    "rows_to_review",
    "rules_shown",
]
