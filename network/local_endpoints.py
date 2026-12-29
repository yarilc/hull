"""Operator-declared local or LAN HTTP/HTTPS endpoints shared by host and proxy.

The same validator runs on the host when an endpoint is added and in the
trusted proxy after a trusted DNS resolution. Refusals name the violated rule
and never echo more than the normalized host. Standard library only, Python 3.9.
"""
import ipaddress
import json
import re

import mirror_policy
from policy import PolicyError, hostname, unique_object

MAX_ENDPOINTS = 64
MAX_SNAPSHOT = 65536
SCHEMES = ('http', 'https')
PORT = re.compile(r'[1-9][0-9]{0,4}')
NUMERIC_LABEL = re.compile(r'(?:0[xX][0-9a-fA-F]+|[0-9]+)')
IPV4_FORM = re.compile(r'[0-9.]+')

# The local address class (design D4): an allowlist, never a denylist.
LOCAL_NETWORKS = tuple(ipaddress.ip_network(value) for value in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16',
    '100.64.0.0/10', '169.254.0.0/16', 'fc00::/7',
))
METADATA = frozenset((
    '169.254.169.254', '169.254.170.2', '169.254.170.23',
    '100.100.100.200', 'fd00:ec2::254', 'fd00:ec2::23',
))


def literal(host):
    """Whether host is an IP literal: canonical dotted-quad IPv4 or IPv6 without a zone."""
    if (not isinstance(host, str) or not host or '%' in host
            or any(char in host for char in '[]/ \\?#@*')):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    if isinstance(address, ipaddress.IPv4Address):
        return str(address) == host
    return True


def local_address(ip):
    """Whether ip belongs to the local address class and is not cloud metadata."""
    if isinstance(ip, str):
        if '%' in ip:
            return False
    try:
        address = ip if isinstance(ip, (ipaddress.IPv4Address, ipaddress.IPv6Address)) else ipaddress.ip_address(ip)
    except (ValueError, TypeError):
        return False
    if getattr(address, 'scope_id', None) is not None:
        return False
    if str(address) in METADATA:
        return False
    return any(address.version == network.version and address in network for network in LOCAL_NETWORKS)


def _forbidden_kind(address):
    """A fixed name for the rule an address outside the local class violates."""
    text = str(address)
    if text in METADATA:
        return 'cloud metadata'
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        return 'IPv4-mapped'
    if address.is_loopback:
        return 'loopback'
    if address.is_unspecified:
        return 'unspecified'
    if address.is_multicast:
        return 'multicast'
    if isinstance(address, ipaddress.IPv6Address) and address in ipaddress.ip_network('fe80::/10'):
        return 'IPv6 link-local'
    if address.is_reserved or text == '255.255.255.255':
        return 'reserved'
    if address.is_global:
        return 'public'
    return 'outside the local address class'


def _safe_host_label(host):
    """A refusal may echo only a normalized bounded host, never raw user input."""
    return host[:255]


def _parse_authority(authority, *, default_port=None):
    """Parse host[:port] or [v6][:port]; return (host, port, address or None, display)."""
    if not authority:
        raise PolicyError('endpoint requires a host and an explicit port')
    if not authority.isascii():
        raise PolicyError('endpoint authority must be ASCII')
    port_text = None
    if authority.startswith('['):
        end = authority.find(']')
        if end < 0:
            raise PolicyError('endpoint IPv6 literal must be bracketed and followed by a port')
        inner = authority[1:end]
        if '%' in inner:
            raise PolicyError('endpoint IP literal must not include a zone (%25 or %)')
        try:
            address = ipaddress.IPv6Address(inner)
        except ValueError:
            raise PolicyError('endpoint bracketed literal must be a valid IPv6 address') from None
        rest = authority[end + 1:]
        if rest == '' and default_port is not None:
            port_text = None
        elif rest.startswith(':'):
            port_text = rest[1:]
        else:
            raise PolicyError('endpoint requires an explicit port after ]')
        host = str(address)
        literal_address = address
        display = '[' + host + ']'
    else:
        if ':' in authority:
            host, _, port_text = authority.rpartition(':')
            if ':' in host:
                raise PolicyError('endpoint IPv6 literals must be bracketed')
        else:
            host, port_text = authority, None
            if default_port is None:
                raise PolicyError('endpoint requires an explicit port')
        if not host:
            raise PolicyError('endpoint requires a host')
        literal_address = None
        if IPV4_FORM.fullmatch(host):
            try:
                address = ipaddress.IPv4Address(host)
            except ValueError:
                raise PolicyError('endpoint IPv4 literal must be canonical dotted-quad') from None
            if str(address) != host:
                raise PolicyError('endpoint IPv4 literal must be canonical dotted-quad')
            literal_address = address
            host = str(address)
            display = host
        else:
            raw = host.lower()
            if raw.endswith('.'):
                raw = raw[:-1]
            if raw == 'localhost' or raw.endswith('.localhost'):
                raise PolicyError('endpoint host must not be localhost or a .localhost name')
            if not host.isascii():
                raise PolicyError('endpoint host must be an ASCII DNS name or IP literal')
            if '.' not in raw:
                raise PolicyError('endpoint host must be a DNS name with at least two labels or bracketed IPv6')
            try:
                host = hostname(host)
            except PolicyError:
                raise PolicyError('endpoint host must be a valid DNS name') from None
            if NUMERIC_LABEL.fullmatch(host.rsplit('.', 1)[-1]):
                raise PolicyError('endpoint host last label must not be numeric')
            display = host
    if port_text is None:
        if default_port is None:
            raise PolicyError('endpoint requires an explicit port')
        port = default_port
    else:
        if not PORT.fullmatch(port_text):
            raise PolicyError('endpoint port must be a number from 1 to 65535 without a leading zero')
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise PolicyError('endpoint port must be a number from 1 to 65535 without a leading zero')
    return host, port, literal_address, display


def authority(text, default_port=None):
    """Parse a D2 host[:port] or [v6][:port] authority without the local class check.

    Returns (host, port, literal_address_or_None). Names are lower-case without
    a trailing dot; IPv6 hosts are canonical without brackets. When default_port
    is given, an omitted port uses it.
    """
    if not isinstance(text, str) or not text or not text.isascii():
        raise PolicyError('endpoint authority must be ASCII text')
    if '@' in text:
        raise PolicyError('endpoint authority must not contain userinfo (@)')
    if '*' in text:
        raise PolicyError('endpoint authority must not contain a wildcard (*)')
    if '\\' in text:
        raise PolicyError('endpoint authority must not contain a backslash')
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in text):
        raise PolicyError('endpoint authority must not contain whitespace or control characters')
    host, port, address, _display = _parse_authority(text, default_port=default_port)
    return host, port, address


def endpoint(text):
    """Parse and normalize an endpoint origin to scheme://host:port."""
    if not isinstance(text, str) or not text:
        raise PolicyError('endpoint must be an http:// or https:// origin with an explicit port')
    if not text.isascii():
        raise PolicyError('endpoint must be ASCII')
    if len(text) > 2048:
        raise PolicyError('endpoint is too long')
    scheme, separator, rest = text.partition('://')
    if not separator:
        raise PolicyError('endpoint must start with http:// or https://')
    if scheme.lower() not in SCHEMES:
        raise PolicyError('endpoint scheme must be http or https')
    scheme = scheme.lower()
    if '@' in rest:
        raise PolicyError('endpoint must not contain userinfo (@)')
    if '*' in rest:
        raise PolicyError('endpoint must not contain a wildcard (*)')
    if '\\' in rest:
        raise PolicyError('endpoint must not contain a backslash (\\)')
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in rest):
        raise PolicyError('endpoint must not contain whitespace or control characters')
    if '?' in rest:
        raise PolicyError('endpoint must not contain a query')
    if '#' in rest:
        raise PolicyError('endpoint must not contain a fragment')
    authority, slash, path = rest.partition('/')
    if slash and path:
        host_guess = authority
        if host_guess.startswith('[') and ']' in host_guess:
            host_guess = host_guess[1:host_guess.index(']')]
        elif ':' in host_guess:
            host_guess = host_guess.rpartition(':')[0]
        if re.fullmatch(r'[0-9]{1,3}', path.rstrip('/')) and (
                IPV4_FORM.fullmatch(host_guess) or ':' in host_guess):
            raise PolicyError('endpoint must name one host, not a CIDR prefix')
        raise PolicyError('endpoint must not contain a path other than /')
    host, port, address, display = _parse_authority(authority)
    if address is not None and not local_address(address):
        raise PolicyError('endpoint address is not allowed: forbidden ' + _forbidden_kind(address)
                          + ' address ' + _safe_host_label(str(address)))
    return f'{scheme}://{display}:{port}'


def entry(text):
    """Build the canonical stored entry {id, url} for an endpoint."""
    url = endpoint(text)
    return {'id': mirror_policy.acl_id('local:' + url), 'url': url}


def _origin(url):
    """Split a canonical endpoint URL into (scheme, host, port); IPv6 host has no brackets."""
    scheme, _, authority = url.partition('://')
    if authority.startswith('['):
        host, _, port = authority[1:].partition(']:')
    else:
        host, _, port = authority.rpartition(':')
    return scheme, host, int(port)


def origin(url):
    """The (scheme, host, port) of a validated canonical endpoint URL."""
    return _origin(url)


def snapshot(value):
    """Validate and canonicalize a local endpoint snapshot."""
    if not isinstance(value, dict) or set(value) != {'schema', 'endpoints'}:
        raise PolicyError('invalid local endpoint snapshot fields')
    if type(value['schema']) is not int or value['schema'] != 1:
        raise PolicyError('unsupported local endpoint snapshot schema')
    entries = value['endpoints']
    if not isinstance(entries, list) or len(entries) > MAX_ENDPOINTS:
        raise PolicyError(f'local endpoint snapshots hold at most {MAX_ENDPOINTS} endpoints')
    result = []
    ids = set()
    schemes = {}
    for item in entries:
        if not isinstance(item, dict) or set(item) != {'id', 'url'}:
            raise PolicyError('invalid local endpoint entry fields')
        if not isinstance(item['url'], str) or not isinstance(item['id'], str):
            raise PolicyError('local endpoint entries require string id and url')
        normalized = entry(item['url'])
        if item != normalized:
            raise PolicyError('local endpoint entry does not match its endpoint')
        if normalized['id'] in ids:
            raise PolicyError('duplicate local endpoint ID')
        scheme, host, port = _origin(normalized['url'])
        key = (host, port)
        if key in schemes and schemes[key] != scheme:
            raise PolicyError('one scheme is allowed per endpoint host and port')
        schemes[key] = scheme
        ids.add(normalized['id'])
        result.append(normalized)
    return {'schema': 1, 'endpoints': result}


def decode(data, limit=MAX_SNAPSHOT):
    """Decode a bounded local endpoint snapshot JSON document with unique keys."""
    if len(data) > limit:
        raise PolicyError('local endpoint snapshot exceeds its size limit')
    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError):
        raise PolicyError('invalid local endpoint snapshot JSON or duplicate keys') from None
