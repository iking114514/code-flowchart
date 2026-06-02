from .python_parser import PythonParser
from .c_parser import CParser
from .cpp_parser import CppParser
from .java_parser import JavaParser

# Cache parser instances — they are stateless per parse call
_PARSER_CACHE = {}

_PARSER_CLASSES = {
    "python": PythonParser,
    "c": CParser,
    "cpp": CppParser,
    "java": JavaParser,
}


def get_parser(language: str):
    """Return a cached parser instance for the given language."""
    lang = language.lower()
    if lang not in _PARSER_CLASSES:
        raise ValueError(
            f"Unsupported language: {language}. "
            f"Supported: {', '.join(_PARSER_CLASSES.keys())}"
        )
    if lang not in _PARSER_CACHE:
        _PARSER_CACHE[lang] = _PARSER_CLASSES[lang]()
    return _PARSER_CACHE[lang]
