"""Spanish and Italian for the suite.

The pages are written in French and English. For Spanish and Italian, a page takes its
English branch, and the English text is translated here, from the catalogs in ``i18n/``
(one JSON file per language, keyed by the English text). Text that is not in a catalog
stays in English.

Streamlit element methods are wrapped once (``install()``), so labels, help texts,
messages and markdown passed to ``st.*``, ``st.sidebar.*`` and columns are translated
without changing the pages. Option values returned by widgets are unchanged: only their
display (``format_func``) is translated. Strings built with f-strings are matched against
catalog templates whose placeholders are ``{0}``, ``{1}``…
"""
import functools
import json
import re
from pathlib import Path

LANGUAGES = ['Français', 'English', 'Español', 'Italiano']
EXTRA = {'Español': 'es', 'Italiano': 'it'}
_DIR = Path(__file__).resolve().parent / 'i18n'
_catalogs, _templates = {}, {}


def _load(code):
    if code not in _catalogs:
        path = _DIR / f'{code}.json'
        data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
        _catalogs[code] = data
        compiled = []
        for key, value in data.items():
            if re.search(r'\{\d+\}', key):
                pattern = ''
                for part in re.split(r'(\{\d+\})', key):
                    if re.fullmatch(r'\{\d+\}', part):
                        pattern += f'(?P<p{part[1:-1]}>.+?)'
                    else:
                        pattern += re.escape(part.replace('{{', '{').replace('}}', '}'))
                compiled.append((re.compile(pattern + r'\Z', re.S), value))
        compiled.sort(key=lambda kv: -len(kv[0].pattern))
        _templates[code] = compiled
    return _catalogs[code], _templates[code]


def current_language():
    try:
        import streamlit as st
        return st.session_state.get('global_language', 'Français')
    except Exception:
        return 'Français'


def base_language(lang):
    """The language whose branch a page should take: French, or English for every other language."""
    return 'Français' if lang == 'Français' else 'English'


@functools.lru_cache(maxsize=20000)
def _translate(text, code):
    catalog, templates = _load(code)
    hit = catalog.get(text)
    if hit:
        return hit
    stripped = text.strip()
    if stripped != text and catalog.get(stripped):
        return text.replace(stripped, catalog[stripped])
    for pattern, value in templates:
        m = pattern.match(text)
        if m:
            out = value
            for name, val in m.groupdict().items():
                out = out.replace('{' + name[1:] + '}', val)
            return out.replace('{{', '{').replace('}}', '}')
    return text


def localize(text, lang=None):
    """Translate English ``text`` into the current language if it is Spanish or Italian."""
    lang = lang or current_language()
    if lang not in EXTRA or not isinstance(text, str) or not text.strip():
        return text
    return _translate(text, EXTRA[lang])


def localize_table(table, lang):
    """For ``{key: {'Français': …, 'English': …}}`` tables: add the current language's entry."""
    if lang in EXTRA:
        for entry in table.values():
            if isinstance(entry, dict) and 'English' in entry:
                entry[lang] = localize(entry['English'], lang)
    return table


def localize_values(mapping, lang):
    """Translate the string values of a flat dict (a page's English text table)."""
    if lang not in EXTRA:
        return mapping
    out = {}
    for k, v in mapping.items():
        if isinstance(v, str):
            out[k] = localize(v, lang)
        elif isinstance(v, (list, tuple)):
            out[k] = type(v)(localize(x, lang) if isinstance(x, str) else x for x in v)
        else:
            out[k] = v
    return out


_LABEL_METHODS = ['title', 'header', 'subheader', 'markdown', 'caption', 'text', 'info', 'warning', 'error', 'success',
                  'toast', 'button', 'download_button', 'link_button', 'checkbox', 'toggle', 'slider', 'select_slider',
                  'number_input', 'text_input', 'text_area', 'file_uploader', 'expander', 'metric', 'popover',
                  'form_submit_button', 'date_input', 'time_input', 'color_picker']
_OPTION_METHODS = ['radio', 'selectbox', 'multiselect', 'select_slider', 'pills', 'segmented_control']
_installed = False


def install():
    """Wrap Streamlit element methods so that English text is shown in Spanish or Italian."""
    global _installed
    if _installed:
        return
    import streamlit as st
    from streamlit.delta_generator import DeltaGenerator

    def wrap(name, options=False):
        orig = getattr(DeltaGenerator, name, None)
        if orig is None or getattr(orig, '_i18n', False):
            return

        @functools.wraps(orig)
        def wrapper(self, *args, **kwargs):
            lang = current_language()
            if lang in EXTRA:
                if args and isinstance(args[0], str):
                    args = (localize(args[0], lang),) + args[1:]
                for key in ('label', 'body', 'help', 'placeholder'):
                    if isinstance(kwargs.get(key), str):
                        kwargs[key] = localize(kwargs[key], lang)
                if options:
                    shown = kwargs.get('format_func') or str
                    kwargs['format_func'] = lambda o, shown=shown: localize(str(shown(o)), lang)
                if name == 'radio' and isinstance(kwargs.get('captions'), (list, tuple)):
                    kwargs['captions'] = [localize(c, lang) for c in kwargs['captions']]
            return orig(self, *args, **kwargs)
        wrapper._i18n = True
        setattr(DeltaGenerator, name, wrapper)

    for name in _LABEL_METHODS:
        wrap(name, options=name in _OPTION_METHODS)
    for name in _OPTION_METHODS:
        wrap(name, options=True)

    orig_tabs = DeltaGenerator.tabs
    if not getattr(orig_tabs, '_i18n', False):
        @functools.wraps(orig_tabs)
        def tabs(self, tabs_labels, *args, **kwargs):
            lang = current_language()
            if lang in EXTRA:
                tabs_labels = [localize(t, lang) for t in tabs_labels]
            return orig_tabs(self, tabs_labels, *args, **kwargs)
        tabs._i18n = True
        DeltaGenerator.tabs = tabs

    orig_write = DeltaGenerator.write
    if not getattr(orig_write, '_i18n', False):
        @functools.wraps(orig_write)
        def write(self, *args, **kwargs):
            lang = current_language()
            if lang in EXTRA:
                args = tuple(localize(a, lang) if isinstance(a, str) else a for a in args)
            return orig_write(self, *args, **kwargs)
        write._i18n = True
        DeltaGenerator.write = write

    # st.title, st.markdown… are bound to the main container at import: rebind them.
    main = st._main
    for name in set(_LABEL_METHODS + _OPTION_METHODS + ['tabs', 'write']):
        if hasattr(st, name) and hasattr(main, name):
            setattr(st, name, getattr(main, name))
    _installed = True
