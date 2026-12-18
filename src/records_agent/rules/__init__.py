"""Rule table: the only source of legal wording."""

from records_agent.rules.load import load_rule_rows
from records_agent.rules.models import RuleRow, RuleType

__all__ = ["RuleRow", "RuleType", "load_rule_rows"]
