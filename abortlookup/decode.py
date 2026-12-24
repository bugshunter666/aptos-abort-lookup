"""Turn an abort into the module constant it names.

Aptos reports an abort as an address, a module and a u64. The framework's own
convention (move-stdlib/sources/error.move) is `canonical(category, reason) =
(category << 16) + reason`, so a value above 0xFFFF carries a category in its
high half and the module's own error code in its low half.
"""
import re
from dataclasses import dataclass

from . import table

ABORT = re.compile(
    r"(?:Move abort in\s+)?(?P<address>0x[0-9a-fA-F]+)::(?P<module>[A-Za-z0-9_]+)"
    r"(?:::(?P<constant>[A-Z0-9_]+))?"
    r"(?:\(|:\s*)(?P<code>0x[0-9a-fA-F]+|\d+)\)?"
)

CATEGORY_SHIFT = 16
CATEGORY_MASK = 0xFFFF


@dataclass
class Abort:
    address: str
    module: str
    code: int

    @property
    def module_id(self):
        return "%s::%s" % (self.address, self.module)

    @property
    def category(self):
        return self.code >> CATEGORY_SHIFT if self.code > CATEGORY_MASK else None

    @property
    def reason(self):
        return self.code & CATEGORY_MASK if self.code > CATEGORY_MASK else self.code


@dataclass
class Explanation:
    abort: Abort
    constant: str = ""
    doc: str = ""
    line: int = 0
    category_name: str = ""
    found: bool = False
    note: str = ""

    def render(self):
        parts = ["%s: %s" % (self.abort.module_id, hex(self.abort.code))]
        if self.abort.category is not None:
            parts.append("category %d%s, reason %d" % (
                self.abort.category,
                " (%s)" % self.category_name if self.category_name else "",
                self.abort.reason,
            ))
        if self.found:
            parts.append("%s - %s" % (self.constant, self.doc) if self.doc else self.constant)
            if self.line:
                parts.append("source line %d" % self.line)
        else:
            parts.append(self.note or "no error constant matches this code")
        return " | ".join(parts)


def parse(text):
    match = ABORT.search(text)
    if not match:
        raise ValueError("could not read an abort from %r" % text)
    return Abort(
        address=table.normalize_address(match.group("address")),
        module=match.group("module"),
        code=int(match.group("code"), 0),
    )


def explain(abort, errors=None, categories=None):
    errors = errors if errors is not None else table.errors()
    categories = categories if categories is not None else table.categories()

    explanation = Explanation(abort=abort)
    if abort.category is not None:
        known = categories.get(str(abort.category))
        explanation.category_name = known["name"] if known else ""

    module = errors.get("modules", {}).get(abort.module_id)
    if module is None:
        explanation.note = "module %s is not in the table" % abort.module_id
        return explanation

    entry = module["errors"].get(str(abort.reason))
    if entry is None:
        explanation.note = "no error constant %d in %s (%d constants known)" % (
            abort.reason, abort.module_id, len(module["errors"]))
        return explanation

    explanation.found = True
    explanation.constant = entry["name"]
    explanation.doc = entry.get("doc", "")
    explanation.line = entry.get("line", 0)
    return explanation
