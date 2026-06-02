"""
Python code parser using tree-sitter.
"""

import tree_sitter_languages as tsl

from .base import BaseParser, Flowchart


class PythonParser(BaseParser):
    def __init__(self):
        super().__init__()
        self._parser = tsl.get_parser("python")

    def parse(self, code: str) -> Flowchart:
        self._reset_counter()
        full_flowchart = Flowchart()
        code_bytes = code.encode("utf-8")
        tree = self._parser.parse(code_bytes)
        root = tree.root_node

        # Find all function definitions
        for child in root.named_children:
            if child.type == "function_definition":
                name_node = self._find_child(child, "name")
                func_name = (
                    self._get_short_text(name_node, code_bytes)
                    if name_node
                    else "function"
                )

                body = self._find_child(child, "body")
                if body:
                    fc = self._build_flowchart(func_name, child, code_bytes, "python")
                    full_flowchart.nodes.extend(fc.nodes)
                    full_flowchart.edges.extend(fc.edges)

        # If no functions found, treat the entire module as a flowchart
        if not full_flowchart.nodes:
            fc = self._build_flowchart("module", root, code_bytes, "python")
            full_flowchart.nodes.extend(fc.nodes)
            full_flowchart.edges.extend(fc.edges)

        return full_flowchart
