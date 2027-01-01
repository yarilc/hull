"""Static validators and mutation checks for pinned Jasper image inputs."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRAGMENT = ROOT / 'Containerfile'
POLICY = ROOT / 'agent/policies/default.json'
FLOATS = {'latest', 'stable', 'main', 'master', 'edge', 'canary'}


def recipe_problems(text, policy):
    """Validate the CPython download and Mistral Vibe install recipe."""
    problems = []
    args = dict(re.findall(r'^ARG ([A-Z0-9_]+)=(\S+)$', text, re.M))
    cpython = args.get('CPYTHON_VERSION', '')
    vibe = args.get('MISTRAL_VIBE_VERSION', '')
    version_match = re.fullmatch(r'(\d+\.\d+\.\d+)\+(\d{8})', cpython)
    if cpython.lower() in FLOATS or not version_match:
        problems.append('CPYTHON_VERSION is missing, floating, or malformed')
        date, encoded = '', ''
    else:
        date = version_match[2]
        encoded = cpython.replace('+', '%2B')
    tested = str(policy.get('tested', {}).get('cli', '')).split()
    if vibe.lower() in FLOATS or not re.fullmatch(r'\d+\.\d+\.\d+', vibe):
        problems.append('MISTRAL_VIBE_VERSION is missing, floating, or malformed')
    if not tested or tested[0] != vibe:
        problems.append('MISTRAL_VIBE_VERSION differs from policy tested.cli')

    flat = text.replace('\\\n', ' ')
    runs = [line for line in flat.splitlines() if re.match(r'^RUN\b', line)]
    curl = next((line for line in runs if 'CPYTHON_URL_' in line), '')
    if '--mount=type=secret,id=build-ca,required=false' not in curl:
        problems.append('curl step lacks build-ca secret mount')
    if 'cat /etc/ssl/certs/ca-certificates.crt > /tmp/cpython/ca.pem' not in curl:
        problems.append('curl CA bundle omits system roots')
    if 'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/cpython/ca.pem; fi' not in curl:
        problems.append('curl CA append is not guarded')
    if '--cacert /tmp/cpython/ca.pem' not in curl:
        problems.append('curl does not use its CA bundle')
    if 'sha256sum --check --strict -' not in curl:
        problems.append('CPython archive checksum verification is missing')
    if not re.search(r'--proto-redir\s+[\'\"]?=https', curl):
        problems.append('curl redirects are not restricted to HTTPS')
    digests = []
    for arch, suffix in (('AMD64', 'x86_64'), ('ARM64', 'aarch64')):
        url = args.get('CPYTHON_URL_' + arch, '')
        digest = args.get('CPYTHON_SHA256_' + arch, '')
        if not date or f'releases/download/{date}/cpython-{encoded}-{suffix}-unknown-linux-gnu-install_only.tar.gz' not in url:
            problems.append(f'CPYTHON_URL_{arch} does not match CPYTHON_VERSION')
        if not re.fullmatch(r'[a-f0-9]{64}', digest):
            problems.append(f'CPYTHON_SHA256_{arch} is missing or has the wrong length')
        if f'$CPYTHON_URL_{arch}' not in curl or f'$CPYTHON_SHA256_{arch}' not in curl:
            problems.append(f'{arch} URL and digest are not used in the curl checksum step')
        digests.append(digest)
    for labels, url_arg, digest_arg in (
            (('x86_64', 'amd64'), 'CPYTHON_URL_AMD64', 'CPYTHON_SHA256_AMD64'),
            (('aarch64', 'arm64'), 'CPYTHON_URL_ARM64', 'CPYTHON_SHA256_ARM64')):
        branch = next((match.group(1) for label in labels if (match := re.search(
            rf'(?:^|[;\s]){label}\)\s*(.*?);;', flat))), '')
        if f'${url_arg}' not in branch or f'${digest_arg}' not in branch:
            problems.append(f'{labels[0]} branch does not pair its URL and digest')
    if len(digests) != 2 or not all(digests) or digests[0] == digests[1]:
        problems.append('per-architecture SHA-256 digests must be distinct')
    if 'rm -rf /tmp/cpython' not in curl:
        problems.append('curl CA bundle is not removed in its RUN step')

    pip = next((line for line in runs if re.search(r'\bpip\s+install\b', line)), '')
    if '--mount=type=secret,id=build-ca,required=false' not in pip:
        problems.append('pip step lacks build-ca secret mount')
    if 'cp /etc/ssl/certs/ca-certificates.crt /tmp/pip-ca.pem' not in pip:
        problems.append('pip CA bundle omits system roots')
    if 'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/pip-ca.pem; fi' not in pip:
        problems.append('pip CA append is not guarded')
    if not re.search(r'PIP_CERT=/tmp/pip-ca\.pem\s+[^;&]*pip\s+install\b', pip):
        problems.append('pip install does not receive temporary PIP_CERT')
    if '--only-binary=:all:' not in pip:
        problems.append('pip install is not binary-only')
    if not re.search(r'\bmistral-vibe==\$\{MISTRAL_VIBE_VERSION\}', pip):
        problems.append('pip install does not pin mistral-vibe to MISTRAL_VIBE_VERSION')
    install = re.search(r'\bpip\s+install\b', pip)
    removal = re.search(r'\brm\s+-f\s+/tmp/pip-ca\.pem\b', pip)
    if install is None or removal is None or removal.start() < install.end():
        problems.append('pip CA bundle is not removed after installation')
    if re.search(r'(?m)^\s*(?:ENV|ARG)\b[^\n]*(?:PIP_CERT|SSL_CERT_FILE|REQUESTS_CA_BUNDLE)', flat):
        problems.append('pip CA variable is persisted with ENV or ARG')
    if re.search(r'(?im)^(?:COPY|ADD)\b[^\n]*(?:build-ca|\.pem\b|\.crt\b|ca-?bundle|\bcerts?\b)', flat):
        problems.append('CA/build-ca material is copied into the image')
    probe = next((line for line in runs if '/usr/local/bin/vibe --version' in line), '')
    if ('/usr/local/bin/vibe --version' not in probe or
            'grep -Fx "vibe ${MISTRAL_VIBE_VERSION}"' not in probe):
        problems.append('build does not verify the installed Vibe version')
    return problems


class ImagePins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = FRAGMENT.read_text(encoding='utf-8')
        cls.policy = json.loads(POLICY.read_text(encoding='utf-8'))

    def test_pins_urls_and_checksums(self):
        self.assertEqual(recipe_problems(self.text, self.policy), [])

    def test_mutated_recipes_fail_each_pin_and_trust_check(self):
        args = dict(re.findall(r'^ARG ([A-Z0-9_]+)=(\S+)$', self.text, re.M))
        cpython = args['CPYTHON_VERSION']
        vibe = args['MISTRAL_VIBE_VERSION']
        match = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)\+(\d{8})', cpython)
        self.assertIsNotNone(match)
        wrong_cpython = f'{match[1]}.{match[2]}.{int(match[3]) - 1}+{match[4]}'
        wrong_vibe = '.'.join((vibe.split('.')[0], vibe.split('.')[1], str(int(vibe.split('.')[2]) - 1)))
        encoded = cpython.replace('+', '%2B')
        wrong_encoded = wrong_cpython.replace('+', '%2B')
        amd64_digest, arm64_digest = args['CPYTHON_SHA256_AMD64'], args['CPYTHON_SHA256_ARM64']
        cases = {
            'CLI drift': (self.text.replace('ARG MISTRAL_VIBE_VERSION=' + vibe,
                                             'ARG MISTRAL_VIBE_VERSION=' + wrong_vibe, 1), self.policy),
            'floating CPython': (self.text.replace('ARG CPYTHON_VERSION=' + cpython,
                                                    'ARG CPYTHON_VERSION=latest', 1), self.policy),
            'floating Vibe': (self.text.replace('ARG MISTRAL_VIBE_VERSION=' + vibe,
                                                 'ARG MISTRAL_VIBE_VERSION=latest', 1), self.policy),
            'URL version mismatch': (self.text.replace(encoded, wrong_encoded, 1), self.policy),
            'unpinned Vibe install': (self.text.replace('mistral-vibe==${MISTRAL_VIBE_VERSION}',
                                                        'mistral-vibe', 1), self.policy),
            'missing Vibe version probe': (self.text.replace('/usr/local/bin/vibe --version | grep -Fx "vibe ${MISTRAL_VIBE_VERSION}"',
                                                              'true', 1), self.policy),
            'swapped x86_64 branch pairing': (self.text.replace('url="$CPYTHON_URL_AMD64"', 'url="$CPYTHON_URL_ARM64"', 1)
                                              .replace('digest="$CPYTHON_SHA256_AMD64"', 'digest="$CPYTHON_SHA256_ARM64"', 1), self.policy),
            'swapped aarch64 branch pairing': (self.text.replace('url="$CPYTHON_URL_ARM64"', 'url="$CPYTHON_URL_AMD64"', 1)
                                               .replace('digest="$CPYTHON_SHA256_ARM64"', 'digest="$CPYTHON_SHA256_AMD64"', 1), self.policy),
            'missing digest': (self.text.replace('ARG CPYTHON_SHA256_AMD64=' + amd64_digest,
                                                  'ARG CPYTHON_SHA256_AMD64=', 1), self.policy),
            'wrong digest length': (self.text.replace(amd64_digest, amd64_digest[:-1], 1), self.policy),
            'duplicate digest': (self.text.replace(arm64_digest, amd64_digest, 1), self.policy),
            'no checksum': (self.text.replace('sha256sum --check --strict -', 'true', 1), self.policy),
            'no binary wheels': (self.text.replace('--only-binary=:all:', '', 1), self.policy),
            'curl trust': (self.text.replace('--cacert /tmp/cpython/ca.pem', '--insecure', 1), self.policy),
            'curl missing CA mount': (self.text.replace('RUN --mount=type=secret,id=build-ca,required=false \\\n    set -eu; mkdir', 'RUN set -eu; mkdir', 1), self.policy),
            'curl unguarded CA append': (self.text.replace(
                'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/cpython/ca.pem; fi',
                'cat /run/secrets/build-ca >> /tmp/cpython/ca.pem', 1), self.policy),
            'curl missing CA bundle removal': (self.text.replace('    rm -rf /tmp/cpython', '    true', 1), self.policy),
            'missing pip mount': (self.text.replace('RUN --mount=type=secret,id=build-ca,required=false \\\n    set -eu; cp', 'RUN set -eu; cp', 1), self.policy),
            'unguarded pip append': (self.text.replace(
                'if [ -s /run/secrets/build-ca ]; then cat /run/secrets/build-ca >> /tmp/pip-ca.pem; fi',
                'cat /run/secrets/build-ca >> /tmp/pip-ca.pem', 1), self.policy),
            'missing PIP_CERT': (self.text.replace('PIP_CERT=/tmp/pip-ca.pem ', '', 1), self.policy),
            'early removal': (self.text.replace('    PIP_CERT=/tmp/pip-ca.pem /opt/vibe-venv/bin/pip install',
                '    rm -f /tmp/pip-ca.pem; PIP_CERT=/tmp/pip-ca.pem /opt/vibe-venv/bin/pip install', 1)
                .replace('    rm -f /tmp/pip-ca.pem; \\\n', '    true; \\\n', 1), self.policy),
            'persisted ENV': (self.text.replace('ENV VIBE_HOME=',
                'ENV PIP_CERT=/tmp/pip-ca.pem \\\n    VIBE_HOME=', 1), self.policy),
            'persisted ARG': (self.text.replace('ARG MISTRAL_VIBE_VERSION=',
                'ARG PIP_CERT=/tmp/pip-ca.pem\nARG MISTRAL_VIBE_VERSION=', 1), self.policy),
            'copied CA': (self.text.replace('COPY network/relay.py',
                'COPY build-ca.pem /tmp/build-ca.pem\nCOPY network/relay.py', 1), self.policy),
        }
        for label, (mutated, policy) in cases.items():
            with self.subTest(label=label):
                self.assertTrue(recipe_problems(mutated, policy), label)


if __name__ == '__main__':
    unittest.main()
