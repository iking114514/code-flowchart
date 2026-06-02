"""
Base parser providing common flowchart-building utilities.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Node:
    id: str
    type: str  # start | end | process | decision | io
    label: str


@dataclass
class Edge:
    id: str
    source: str
    target: str
    label: Optional[str] = None


@dataclass
class Flowchart:
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)

    def to_dict(self):
        return {
            "nodes": [n.__dict__ for n in self.nodes],
            "edges": [e.__dict__ for e in self.edges],
        }


class BaseParser(ABC):
    """Abstract base for language-specific tree-sitter parsers."""

    def __init__(self):
        self._counter = 0
        self.flowchart: Flowchart | None = None

    def _next_id(self) -> str:
        self._counter += 1
        return f"n{self._counter}"

    def _reset_counter(self):
        self._counter = 0

    def _make_node(self, type: str, label: str) -> Node:
        return Node(id=self._next_id(), type=type, label=label)

    def _make_edge(self, source: str, target: str, label: str | None = None) -> Edge:
        return Edge(id=f"e{source}-{target}", source=source, target=target, label=label)

    def _get_text(self, node, code: bytes) -> str:
        """Extract source text of a tree-sitter node."""
        return code[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def _get_short_text(self, node, code: bytes, max_len: int = 60) -> str:
        """Get source text, truncating long statements."""
        text = self._get_text(node, code).strip()
        # Collapse whitespace
        text = " ".join(text.split())
        if len(text) > max_len:
            text = text[: max_len - 3] + "..."
        return text

    def _find_child(self, node, type_name: str):
        """Find the first named child with the given type."""
        for child in node.named_children:
            if child.type == type_name:
                return child
        return None

    def _find_children(self, node, type_name: str) -> list:
        """Find all named children with the given type."""
        return [c for c in node.named_children if c.type == type_name]

    @abstractmethod
    def parse(self, code: str) -> Flowchart:
        """Parse source code and return a Flowchart."""
        ...

    def _is_io_call(self, node, code: bytes) -> bool:
        """Check if a call expression is an I/O operation."""
        text = self._get_text(node, code).lower()
        io_keywords = [
            "print", "input", "scanf", "printf", "puts", "gets",
            "cout", "cin", "cerr", "system.out.print", "system.out.println",
            "system.err.print", "console.log", "readline",
        ]
        return any(kw in text for kw in io_keywords)

    def _find_body_node(self, node):
        """Find the body/block child of a control-flow node.

        Different languages use different node type names:
        - Python: "block"
        - C/C++: "body" or "compound_statement"
        - Java: "body" or "block"
        """
        for type_name in ("body", "block", "compound_statement",
                          "consequence", "suite", "statement_block"):
            found = self._find_child(node, type_name)
            if found is not None:
                return found
        return None

    def _find_condition_node(self, node):
        """Find the condition expression of an if/while/for node.

        For Python, the condition might be the first named child
        that isn't a block/body/else-clause.
        """
        # Try explicit condition names first
        for type_name in ("condition", "parenthesized_expression", "subject"):
            found = self._find_child(node, type_name)
            if found is not None:
                return found

        # Fallback: first named child that's not a container
        container_types = {
            "block", "body", "compound_statement", "consequence",
            "alternative", "else_clause", "elif_clause", "else",
            "suite", "statement_block", "initializer", "update",
        }
        for child in node.named_children:
            if child.type not in container_types:
                return child
        return None

    def _find_alternative_node(self, node):
        """Find the else/alternative branch of an if statement."""
        for type_name in ("alternative", "else_clause", "else"):
            found = self._find_child(node, type_name)
            if found is not None:
                return found
        return None

    def _find_elif_nodes(self, node):
        """Find elif/else-if clauses (Python-style elif, C/Java: else-if)."""
        result = []
        for child in node.named_children:
            if child.type in ("elif_clause", "else_if_clause", "elseif"):
                result.append(child)
        return result

    def _build_flowchart(
        self,
        func_name: str,
        body_node,
        code: bytes,
        language: str,
    ) -> Flowchart:
        """
        Walk the function body AST and build flowchart nodes + edges.

        Handles all 4 languages (Python, C, C++, Java) by searching
        for multiple AST node type name variants at each step.
        """
        fc = Flowchart()
        prev_id: Optional[str] = None  # tail of the current linear chain

        def add_node(type: str, label: str) -> str:
            nonlocal prev_id
            node = Node(id=self._next_id(), type=type, label=label)
            fc.nodes.append(node)
            if prev_id is not None:
                fc.edges.append(
                    Edge(id=f"e{prev_id}-{node.id}",
                         source=prev_id, target=node.id))
            prev_id = node.id
            return node.id

        def walk(node):
            nonlocal prev_id

            if node is None:
                return prev_id

            node_type = node.type

            # ---- Container nodes: transparent, just recurse ----
            if node_type in ("block", "compound_statement", "body",
                             "suite", "statement_block", "program"):
                for child in node.named_children:
                    walk(child)
                return prev_id

            # ---- Function / method entry ----
            if node_type in ("function_definition", "method_declaration",
                             "constructor_declaration"):
                # The start node was already added by the caller using func_name.
                # Just walk the body.
                body = self._find_body_node(node)
                if body:
                    walk(body)
                return prev_id

            # ---- If statement (with elif / else-if / else chains) ----
            if node_type in ("if_statement", "if"):
                cond_node = self._find_condition_node(node)
                cond_text = (self._get_short_text(cond_node, code)
                             if cond_node else "?")
                cond_id = add_node("decision", f"if ({cond_text})")

                def _last_is_end() -> bool:
                    return bool(fc.nodes and fc.nodes[-1].type == "end")

                def _add_direct_node(type_str: str, label: str,
                                     from_id: str) -> str:
                    """Add a node linked from a specific source (not prev_id)."""
                    nid = self._next_id()
                    fc.nodes.append(
                        Node(id=nid, type=type_str, label=label))
                    fc.edges.append(
                        Edge(id=f"e{from_id}-{nid}",
                             source=from_id, target=nid))
                    return nid

                # True branch — walk body block or direct statements
                body = self._find_body_node(node)
                prev_id = cond_id
                if body:
                    walk(body)
                else:
                    # No body block (e.g. C single-statement if):
                    # walk direct statement children, skipping
                    # condition / else / elif nodes
                    skip_types = {
                        "else_clause", "else", "elif_clause", "alternative",
                        "parenthesized_expression", "comment",
                    }
                    # Also skip the condition node we already identified
                    if cond_node:
                        skip_types.add(cond_node.type)
                    for child in node.named_children:
                        if child.type not in skip_types:
                            walk(child)
                true_end = prev_id if prev_id != cond_id else cond_id
                true_terminated = (
                    _last_is_end() if true_end != cond_id else False
                )

                # Elif chain: each elif linked from the PREVIOUS condition's
                # false exit (cascading if-else pattern)
                elif_nodes = self._find_elif_nodes(node)
                elif_ends = []
                prev_false_source = cond_id  # first elif comes from if
                for elif_node in elif_nodes:
                    elif_cond = self._find_condition_node(elif_node)
                    elif_cond_text = (self._get_short_text(elif_cond, code)
                                      if elif_cond else "?")
                    elif_cond_id = _add_direct_node(
                        "decision", f"elif ({elif_cond_text})",
                        prev_false_source)

                    elif_body = self._find_body_node(elif_node)
                    prev_id = elif_cond_id
                    if elif_body:
                        walk(elif_body)
                    else:
                        # Walk direct statement children of elif
                        elif_cond_n = self._find_condition_node(elif_node)
                        for child in elif_node.named_children:
                            if child.type not in ("else_clause", "else",
                                                  "parenthesized_expression",
                                                  "comment", "block"):
                                if elif_cond_n and child == elif_cond_n:
                                    continue
                                walk(child)
                    elif_end = (prev_id if prev_id != elif_cond_id
                                else elif_cond_id)
                    elif_terminated = (_last_is_end()
                                       if elif_end != elif_cond_id else False)
                    elif_ends.append((elif_cond_id, elif_end, elif_terminated))
                    prev_false_source = elif_cond_id  # next elif comes from here

                # Else / final false branch
                alt_node = self._find_alternative_node(node)
                false_end = prev_false_source  # default
                false_terminated = False
                if alt_node is not None:
                    # Link else from last false source
                    prev_id = prev_false_source
                    # Walk else body; if no body block, walk direct statements
                    alt_body = self._find_body_node(alt_node)
                    if alt_body:
                        walk(alt_body)
                    else:
                        for child in alt_node.named_children:
                            if child.type not in ("else_clause", "else",
                                                  "parenthesized_expression",
                                                  "comment", "block"):
                                walk(child)
                    false_end = (prev_id
                                 if prev_id != prev_false_source
                                 else prev_false_source)
                    false_terminated = (
                        _last_is_end()
                        if false_end != prev_false_source else False
                    )

                # Collect non-terminating branch endpoints for merge
                continuations = []
                if not true_terminated and true_end != cond_id:
                    continuations.append(true_end)
                for el_cond_id, el_end, el_term in elif_ends:
                    if not el_term and el_end != el_cond_id:
                        continuations.append(el_end)
                if (not false_terminated and not alt_node
                        and prev_false_source != cond_id):
                    continuations.append(prev_false_source)
                if not false_terminated and alt_node and false_end != prev_false_source:
                    continuations.append(false_end)
                # If a branch body is empty, continue from the condition itself
                if true_end == cond_id:
                    continuations.append(cond_id)
                for el_cond_id, el_end, el_term in elif_ends:
                    if el_end == el_cond_id:
                        continuations.append(el_cond_id)

                # Merge or pick continuation
                unique_conts = list(dict.fromkeys(continuations))
                if len(unique_conts) == 0:
                    prev_id = cond_id
                elif len(unique_conts) == 1:
                    prev_id = unique_conts[0]
                else:
                    prev_id = None
                    merge_id = add_node("process", "")
                    for cont_id in unique_conts:
                        fc.edges.append(
                            Edge(id=f"e{cont_id}-{merge_id}",
                                 source=cont_id, target=merge_id))
                    prev_id = merge_id

                return prev_id

            # ---- For loop ----
            # Standard flowchart: [init] → ◇(cond) → [body] → [update] → back to ◇
            if node_type in ("for_statement", "for",
                             "enhanced_for_statement"):

                # Classify children of for_statement into:
                #   init, condition, update, body
                body_node = self._find_body_node(node)
                init_node = None
                cond_node = None
                update_node = None

                # Detect Python-style for: identifier + iterable (no init/update)
                is_python_style = (
                    len([c for c in node.named_children
                         if c.type not in ("block", "body",
                                           "compound_statement")]) <= 2
                    and body_node is not None
                )

                # Language-specific extraction
                lang_specific_init = self._find_child(node, "initializer")
                lang_specific_update = self._find_child(node, "update")
                lang_specific_cond = self._find_child(node, "condition")

                if is_python_style:
                    # Python: for x in iterable — no init/update, just condition
                    init_node = None  # combined into condition
                    update_node = None
                    # Find the non-body named children
                    parts = [c for c in node.named_children
                             if c != body_node]
                    if len(parts) >= 2:
                        cond_node = node  # use entire for header
                    elif len(parts) == 1:
                        cond_node = parts[0]
                elif lang_specific_init or lang_specific_update or lang_specific_cond:
                    # Java / some C++ variants use these names
                    init_node = lang_specific_init
                    cond_node = lang_specific_cond or self._find_condition_node(node)
                    update_node = lang_specific_update
                else:
                    # C / general: walk named children before the body
                    pre_body = []
                    for child in node.named_children:
                        if child == body_node:
                            break
                        pre_body.append(child)
                    # Classify pre-body children by naming pattern
                    # Priority: explicit names > expression-like > declaration-like
                    for child in pre_body:
                        ct = child.type
                        # Explicit condition types
                        if ("condition" in ct or "comparison" in ct
                                or "parenthesized" in ct):
                            cond_node = child
                        # Explicit update types (update_expression, increment, etc.)
                        elif "update" in ct:
                            update_node = child
                        # Explicit init types
                        elif "declaration" in ct or "variable" in ct:
                            init_node = child
                        # binary_expression = likely condition
                        elif ct == "binary_expression":
                            cond_node = child
                        # Generic expression = likely update
                        elif "expression" in ct:
                            if update_node is None:
                                update_node = child

                    # Fill in gaps
                    remaining = [c for c in pre_body
                                 if c not in (init_node, cond_node, update_node)]
                    for child in remaining:
                        ct = child.type
                        if init_node is None:
                            init_node = child
                        elif cond_node is None:
                            cond_node = child
                        elif update_node is None:
                            update_node = child
                    # For Python for loops
                    if init_node is None and cond_node is None:
                        left = self._find_child(node, "left")
                        right = self._find_child(node, "right")
                        if left:
                            init_node = left
                            cond_node = right or left

                # Step 1: Initialization → process node
                # Python for: skip init (combined into condition)
                if init_node is not None:
                    init_text = self._get_short_text(init_node, code)
                    add_node("process", init_text)

                # Step 2: Condition → decision diamond
                if is_python_style:
                    # Python: extract loop var + iterable from for header
                    parts = [c for c in node.named_children
                             if c != body_node]
                    if len(parts) >= 2:
                        cond_text = (f"{self._get_short_text(parts[0], code)} in "
                                     f"{self._get_short_text(parts[1], code)}")
                    elif len(parts) == 1:
                        cond_text = self._get_short_text(parts[0], code)
                    else:
                        cond_text = self._get_short_text(node, code)
                elif cond_node is not None:
                    cond_text = self._get_short_text(cond_node, code)
                else:
                    cond_text = "?"
                cond_id = add_node("decision", f"for {cond_text}")

                # Step 3: Loop body (or direct statements)
                prev_id = cond_id
                if body_node is not None:
                    walk(body_node)
                else:
                    skip = {"declaration", "binary_expression",
                            "update_expression", "parenthesized_expression",
                            "initializer", "update", "condition", "comment"}
                    if init_node:
                        skip.add(init_node.type)
                    if cond_node:
                        skip.add(cond_node.type)
                    if update_node:
                        skip.add(update_node.type)
                    for child in node.named_children:
                        if child.type not in skip:
                            walk(child)
                body_end = prev_id if prev_id != cond_id else cond_id

                # Step 4: Update/increment → process node
                if update_node is not None:
                    upd_text = self._get_short_text(update_node, code)
                    add_node("process", upd_text)
                    update_end = prev_id
                else:
                    update_end = body_end

                # Step 5: Loop back edge from update to condition
                fc.edges.append(
                    Edge(id=f"e{update_end}-{cond_id}",
                         source=update_end, target=cond_id, label="loop"))

                # Exit = false branch of the condition
                prev_id = cond_id
                return cond_id

            # ---- While loop ----
            if node_type in ("while_statement", "while",
                             "do_statement", "do"):
                cond_node = self._find_condition_node(node)
                cond_text = (self._get_short_text(cond_node, code)
                             if cond_node else "?")
                is_do_while = "do" in node_type and "while" not in node_type
                prefix = "while" if not is_do_while else "do-while"
                cond_id = add_node("decision", f"{prefix} {cond_text}")

                # Walk body or direct statements
                body = self._find_body_node(node)
                prev_id = cond_id
                if body:
                    walk(body)
                else:
                    for child in node.named_children:
                        if child.type not in ("parenthesized_expression",
                                              "condition", "comment"):
                            walk(child)
                body_end = prev_id if prev_id != cond_id else cond_id

                # Loop back edge
                fc.edges.append(
                    Edge(id=f"e{body_end}-{cond_id}",
                         source=body_end, target=cond_id, label="loop"))

                prev_id = cond_id
                return cond_id

            # ---- Switch / match ----
            if node_type in ("switch_statement", "switch",
                             "switch_expression", "switch_block",
                             "match_statement", "match"):
                cond_node = self._find_condition_node(node)
                cond_text = (self._get_short_text(cond_node, code)
                             if cond_node else "?")
                cond_id = add_node("decision", f"switch ({cond_text})")

                body = self._find_body_node(node)
                if body:
                    for child in body.named_children:
                        if child.type in (
                            "case_statement", "case",
                            "switch_block_statement_group",
                            "case_clause", "case_pattern",
                        ):
                            prev_id = cond_id
                            walk(child)
                        elif child.type in ("default_statement",
                                            "default", "default_clause"):
                            prev_id = cond_id
                            walk(child)
                        else:
                            walk(child)
                prev_id = cond_id
                return cond_id

            # ---- Return statement (end node) ----
            if node_type in ("return_statement", "return"):
                text = self._get_short_text(node, code)
                add_node("end", text)
                return prev_id

            # ---- Throw / raise ----
            if node_type in ("throw_statement", "throw", "raise_statement"):
                text = self._get_short_text(node, code)
                add_node("end", text)
                return prev_id

            # ---- Try-catch ----
            if node_type in ("try_statement", "try",
                             "try_with_resources_statement"):
                body = self._find_body_node(node)
                if body:
                    walk(body)
                for child in node.named_children:
                    if child.type in ("catch_clause", "catch",
                                      "finally_clause", "finally",
                                      "except_clause",
                                      "except_group_clause"):
                        walk(child)
                return prev_id

            # ---- Expression / declaration → process or io ----
            if node_type in (
                "expression_statement", "declaration",
                "expression", "assignment",
                "augmented_assignment", "call",
                "variable_declaration",
                "local_variable_declaration",
                "field_declaration",
            ):
                text = self._get_short_text(node, code)
                children_text = self._get_text(node, code).lower()
                io_patterns = [
                    "print", "scanf", "printf", "puts", "gets",
                    "cout", "cin", "cerr",
                    "system.out.print", "system.out.println",
                    "system.err.print",
                ]
                is_io = any(p in children_text for p in io_patterns)
                add_node("io" if is_io else "process", text)
                return prev_id

            # ---- Generic: recurse into unrecognized nodes ----
            if node.named_children:
                for child in node.named_children:
                    walk(child)
                return prev_id

            return prev_id

        # ---- Main flow ----
        # Add the start node using the caller-provided function name
        add_node("start", func_name)

        # Walk the body. If body_node is a function_definition, walk() will
        # find its body block; otherwise walk the statements directly.
        walk(body_node)

        # Ensure there's an end node if the flowchart has content
        has_end = any(n.type == "end" for n in fc.nodes)
        if not has_end and fc.nodes:
            add_node("end", "return")

        # Post-process: label decision edges per ISO 5807 (Y/N)
        self._label_decision_edges(fc)

        return fc

    def _label_decision_edges(self, fc: Flowchart):
        """
        Label edges from decision nodes as Y/N per ISO 5807 / GB/T 1526.
        First outgoing edge → "Y", second → "N", subsequent → "N".
        Existing labels (like "loop") are preserved.
        """
        # Find all decision nodes
        decision_ids = {n.id for n in fc.nodes if n.type == "decision"}

        # Group outgoing edges by source decision node
        from_decision: dict[str, list[Edge]] = {}
        for edge in fc.edges:
            if edge.source in decision_ids:
                from_decision.setdefault(edge.source, []).append(edge)

        # Assign Y/N labels to unlabeled edges
        label_order = ["Y", "N"]
        for edges in from_decision.values():
            for i, edge in enumerate(edges):
                if edge.label is None:
                    edge.label = label_order[i] if i < len(label_order) else "N"
