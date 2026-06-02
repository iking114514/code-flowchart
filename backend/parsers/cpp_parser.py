"""
C++ code parser using tree-sitter.
"""

import tree_sitter_languages as tsl

from .base import BaseParser, Flowchart


class CppParser(BaseParser):
    def __init__(self):
        super().__init__()
        self._parser = tsl.get_parser("cpp")

    def parse(self, code: str) -> Flowchart:
        self._reset_counter()
        full_flowchart = Flowchart()
        code_bytes = code.encode("utf-8")
        tree = self._parser.parse(code_bytes)
        root = tree.root_node

        # Find all function definitions (not inside other functions)
        for child in root.named_children:
            if child.type == "function_definition":
                declarator = self._find_child(child, "function_declarator") or self._find_child(child, "declarator")
                if declarator:
                    func_name = self._extract_name(declarator, code_bytes)
                else:
                    func_name = "function"

                body = self._find_child(child, "body") or self._find_child(
                    child, "compound_statement"
                )
                if body:
                    fc = self._build_flowchart(func_name, child, code_bytes, "cpp")
                    full_flowchart.nodes.extend(fc.nodes)
                    full_flowchart.edges.extend(fc.edges)

        if not full_flowchart.nodes:
            fc = self._build_flowchart("main", root, code_bytes, "cpp")
            full_flowchart.nodes.extend(fc.nodes)
            full_flowchart.edges.extend(fc.edges)

        return full_flowchart

    def _extract_name(self, node, code_bytes: bytes) -> str:
        """Recursively find the function name from a declarator node."""
        for child in node.named_children:
            if child.type == "identifier":
                return self._get_text(child, code_bytes)
            if child.type in (
                "function_declarator",
                "pointer_declarator",
                "array_declarator",
                "reference_declarator",
                "init_declarator",
                "qualified_identifier",
                "template_function",
                "operator_name",
                "destructor_name",
            ):
                return self._extract_name(child, code_bytes)
            if child.type == "field_identifier":
                return self._get_text(child, code_bytes)
        return self._get_short_text(node, code_bytes)
