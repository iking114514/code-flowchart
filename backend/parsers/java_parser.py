"""
Java code parser using tree-sitter.
"""

import tree_sitter_languages as tsl

from .base import BaseParser, Flowchart


class JavaParser(BaseParser):
    def __init__(self):
        super().__init__()
        self._parser = tsl.get_parser("java")

    def parse(self, code: str) -> Flowchart:
        self._reset_counter()
        full_flowchart = Flowchart()
        code_bytes = code.encode("utf-8")
        tree = self._parser.parse(code_bytes)
        root = tree.root_node

        # Find all method declarations
        self._walk_class_or_file(root, code_bytes, full_flowchart)

        if not full_flowchart.nodes:
            fc = self._build_flowchart("main", root, code_bytes, "java")
            full_flowchart.nodes.extend(fc.nodes)
            full_flowchart.edges.extend(fc.edges)

        return full_flowchart

    def _walk_class_or_file(self, root_node, code_bytes: bytes, fc: Flowchart):
        """Walk program/class_declaration to find methods."""
        for child in root_node.named_children:
            if child.type in ("method_declaration", "constructor_declaration"):
                name_node = self._find_child(child, "identifier")
                func_name = (
                    self._get_short_text(name_node, code_bytes)
                    if name_node
                    else "method"
                )
                body = self._find_child(child, "body") or self._find_child(
                    child, "block"
                )
                if body:
                    result = self._build_flowchart(func_name, child, code_bytes, "java")
                    fc.nodes.extend(result.nodes)
                    fc.edges.extend(result.edges)

            elif child.type == "class_declaration":
                body = self._find_child(child, "body")
                if body:
                    self._walk_class_or_file(body, code_bytes, fc)

            elif child.type in ("program", "block", "interface_declaration"):
                self._walk_class_or_file(child, code_bytes, fc)
