import pydataui as pdu
from pydataui.dx import _add_component


def heading(content: str, level: int = 1, class_name: str = "", **kwargs) -> pdu.Heading:
    """Render a Tailwind-styled heading inside the active PyDataUI container."""
    return _add_component(pdu.Heading(content, level=level, class_name=class_name, **kwargs))


def txt(content: str, class_name: str = "", **kwargs) -> pdu.Text:
    """Render a Tailwind-styled text span/block inside the active PyDataUI container."""
    return _add_component(pdu.Text(content, class_name=class_name, **kwargs))
