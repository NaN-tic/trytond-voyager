import re

from trytond.tools import slugify as _slugify

_HEADING_PATTERN = re.compile(r'(?P<prefix></?)h(?P<level>[1-6])(?=[\s>])')


def slugify(text):
    if not text:
        return ''
    return _slugify(text).lower()



def rebase_html_headings(rendered, start_level, base_level=None):
    """Move headings together, using the shallowest heading as the default base."""
    if base_level is None:
        base_level = min(
            (int(match['level']) for match in _HEADING_PATTERN.finditer(rendered)
                if match['prefix'] == '<'), default=start_level)
    offset = start_level - base_level
    if not offset:
        return rendered

    def shift_heading(match):
        level = max(1, min(int(match['level']) + offset, 6))
        return f"{match['prefix']}h{level}"

    return _HEADING_PATTERN.sub(shift_heading, rendered)
