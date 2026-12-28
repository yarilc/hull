"""Rewrite the package download references in approved registry metadata."""

import hashlib
import html
from html.parser import HTMLParser
import json
import re
from urllib.parse import urljoin, urlsplit

PYTHON_FILE = re.compile(r'.+\.(?:whl|tar\.gz|tar\.bz2|tar\.xz|zip)(?:\.metadata)?')
PROJECT = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
PYPI_ATTRIBUTES = ('data-requires-python', 'data-yanked', 'data-core-metadata', 'data-dist-info-metadata')
MAX_MEMBER = 4 << 20
MAX_MEMBERS = 100_000
WINDOW = 16 << 10


class IndexTooLarge(ValueError):
    pass


def _reject_constant(value):
    raise ValueError('invalid JSON constant: ' + value)


DECODER = json.JSONDecoder(parse_constant=_reject_constant)


def python_index(path):
    return path == 'simple/' or (path.startswith('simple/') and path.endswith('/')
                                 and PROJECT.fullmatch(path[7:-1]) is not None)


def absolute_link(raw, destination):
    if not isinstance(raw, str) or len(raw) > 4096 or any(ord(c) <= 32 or c == '\\' for c in raw):
        return None
    try:
        url = urlsplit(urljoin(destination, raw))
    except ValueError:
        return None
    return url if url.scheme == 'https' and url.hostname and url.username is None and not url.query else None


class SimplePage(HTMLParser):
    def __init__(self, link):
        super().__init__(convert_charrefs=True)
        self.link = link
        self.links = []

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        raw = values.get('href')
        if tag != 'a' or raw is None:
            return
        result = self.link(raw)
        if result is None:
            return
        href, title = result
        rendered = [f'href="{html.escape(href, quote=True)}"']
        for name in PYPI_ATTRIBUTES:
            if name in values:
                rendered.append(f'{name}="{html.escape(values[name] or "", quote=True)}"')
        self.links.append('<a ' + ' '.join(rendered) + '>' + html.escape(title) + '</a>')


def pypi(data, content_type, link):
    if 'json' in content_type:
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError('invalid PyPI JSON')
        for key in ('files', 'projects'):
            if key not in value:
                continue
            items = value[key]
            if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
                raise ValueError('invalid PyPI JSON')
            if key == 'projects':
                continue
            rewritten = []
            for item in items:
                mapped = link(item.get('url'))
                if mapped:
                    rewritten.append(item | {'url': mapped[0]})
            value[key] = rewritten
        return json.dumps(value, separators=(',', ':'), allow_nan=False).encode()
    page = SimplePage(link)
    page.feed(data.decode('utf-8'))
    page.close()
    return ('<!doctype html><html><body>\n' + '\n'.join(page.links) + '\n</body></html>\n').encode()


def _skip_whitespace(data, position):
    length = len(data)
    while position < length and data[position] in (32, 9, 10, 13):
        position += 1
    return position


def _json_error_is_truncated(text, error):
    if error.pos >= len(text):
        return True
    if error.msg.startswith('Unterminated string'):
        return True
    tail = text[error.pos:]
    if error.msg == 'Expecting value':
        if not tail or tail == '-' or any(item.startswith(tail) for item in ('true', 'false', 'null')):
            return True
        if re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:\.[0-9]*)?(?:[eE][+-]?[0-9]*)?', tail):
            return True
    if error.msg == 'Invalid \\uXXXX escape':
        return re.fullmatch(r'\\?u[0-9a-fA-F]{0,4}', tail) is not None
    if error.msg == 'Invalid \\escape':
        return tail == '\\'
    return False


def value_at(data, position):
    position = _skip_whitespace(data, position)
    length = len(data)
    if position >= length:
        raise ValueError('missing JSON value')
    window = min(WINDOW, MAX_MEMBER)
    while True:
        end = min(length, position + window)
        while end < length and (data[end] & 0xC0) == 0x80:
            end -= 1
        if end <= position:
            if window >= MAX_MEMBER:
                raise IndexTooLarge('JSON member too large')
            window = min(MAX_MEMBER, window * 2)
            continue
        try:
            text = bytes(data[position:end]).decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('invalid UTF-8') from None
        try:
            value, end_chars = DECODER.raw_decode(text)
        except json.JSONDecodeError as error:
            if end >= length or not _json_error_is_truncated(text, error):
                raise ValueError('invalid JSON value') from error
            if window >= MAX_MEMBER:
                raise IndexTooLarge('JSON member too large') from None
            window = min(MAX_MEMBER, window * 2)
            continue
        consumed = len(text[:end_chars].encode('utf-8'))
        if position + consumed < end:
            following = data[position + consumed]
            if following in (32, 9, 10, 13, 44, 58, 125, 93):
                return value, position + consumed
            if end >= length:
                raise ValueError('invalid JSON value')
            if window >= MAX_MEMBER:
                raise IndexTooLarge('JSON member too large')
            window = min(MAX_MEMBER, window * 2)
            continue
        if end >= length:
            return value, position + consumed
        if window >= MAX_MEMBER:
            raise IndexTooLarge('JSON member too large')
        window = min(MAX_MEMBER, window * 2)


def _digest(name):
    return hashlib.blake2b(name.encode('utf-8'), digest_size=16).digest()


def _dump(value):
    return json.dumps(value, separators=(',', ':'), allow_nan=False).encode('utf-8')


def _versions_pieces(data, position, link):
    length = len(data)
    position = _skip_whitespace(data, position)
    names = set()
    count = 0
    first = True
    yield b'{'
    if position < length and data[position] == 125:
        position += 1
        yield b'}'
        return position
    while True:
        position = _skip_whitespace(data, position)
        name, position = value_at(data, position)
        if not isinstance(name, str):
            raise ValueError('invalid npm registry metadata')
        count += 1
        if count > MAX_MEMBERS:
            raise IndexTooLarge('too many versions')
        digest = _digest(name)
        if digest in names:
            raise ValueError('duplicate version')
        names.add(digest)
        position = _skip_whitespace(data, position)
        if position >= length or data[position] != 58:
            raise ValueError('invalid npm registry metadata')
        position = _skip_whitespace(data, position + 1)
        item, position = value_at(data, position)
        approved = None
        if isinstance(item, dict):
            dist = item.get('dist')
            if isinstance(dist, dict):
                mapped = link(dist.get('tarball'))
                if mapped:
                    approved = item | {'dist': dist | {'tarball': mapped[0]}}
        if approved is not None:
            if not first:
                yield b','
            first = False
            yield _dump(name) + b':' + _dump(approved)
        position = _skip_whitespace(data, position)
        if position >= length:
            raise ValueError('invalid npm registry metadata')
        if data[position] == 44:
            position = _skip_whitespace(data, position + 1)
            if position < length and data[position] == 125:
                raise ValueError('invalid npm registry metadata')
            continue
        if data[position] == 125:
            position += 1
            yield b'}'
            return position
        raise ValueError('invalid npm registry metadata')


def npm_pieces(data, link):
    length = len(data)
    position = _skip_whitespace(data, 0)
    if position >= length or data[position] != 123:
        raise ValueError('invalid npm registry metadata')
    position = _skip_whitespace(data, position + 1)
    names = set()
    count = 0
    first = True
    versions_seen = False
    yield b'{'
    if position < length and data[position] == 125:
        position += 1
    else:
        while True:
            position = _skip_whitespace(data, position)
            name, position = value_at(data, position)
            if not isinstance(name, str):
                raise ValueError('invalid npm registry metadata')
            count += 1
            if count > MAX_MEMBERS:
                raise IndexTooLarge('too many package members')
            digest = _digest(name)
            if digest in names:
                raise ValueError('duplicate package member')
            names.add(digest)
            position = _skip_whitespace(data, position)
            if position >= length or data[position] != 58:
                raise ValueError('invalid npm registry metadata')
            position = _skip_whitespace(data, position + 1)
            if position >= length:
                raise ValueError('invalid npm registry metadata')
            if name == 'versions':
                versions_seen = True
                if data[position] != 123:
                    raise ValueError('invalid npm versions')
                position += 1
                if not first:
                    yield b','
                first = False
                yield b'"versions":'
                position = yield from _versions_pieces(data, position, link)
            else:
                value, position = value_at(data, position)
                if not first:
                    yield b','
                first = False
                yield _dump(name)
                yield b':'
                yield _dump(value)
            position = _skip_whitespace(data, position)
            if position >= length:
                raise ValueError('invalid npm registry metadata')
            if data[position] == 44:
                position = _skip_whitespace(data, position + 1)
                if position < length and data[position] == 125:
                    raise ValueError('invalid npm registry metadata')
                continue
            if data[position] == 125:
                position += 1
                break
            raise ValueError('invalid npm registry metadata')
    if not versions_seen:
        raise ValueError('invalid npm registry metadata')
    position = _skip_whitespace(data, position)
    if position != length:
        raise ValueError('invalid npm registry metadata')
    yield b'}'


def npm(data, link):
    return b''.join(npm_pieces(data, link))
