"""Audit CSS/SVG direction variants and GLSL candidates without source execution.

Candidates require explicit human/agent review before the hash-pinned
consolidation policy changes. This module never removes catalogue records.
"""
from pathlib import Path
from collections import defaultdict, Counter
from decimal import Decimal, getcontext
getcontext().prec = 600
import json, hashlib, copy, re, sys, xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.duplicate_audit_svg import _parse, _canonical, _local, PATH_TOKEN, NUMBER
from scripts.duplicate_audit_css import record as css_record
from scripts.duplicate_audit_other import audit_glsl
MATS = [(1, 0, 0, 1), (-1, 0, 0, 1), (1, 0, 0, -1), (-1, 0, 0, -1), (0, 1, 1, 0), (0, -1, 1, 0), (0, 1, -1, 0), (0, -1, -1, 0)]
EXCLUDED_SOURCES = {'Colorcet', 'Scientific Colour Maps', 'Wes Anderson', 'cmocean'}
PROHIBITED = {'filter', 'linearGradient', 'radialGradient', 'mask', 'pattern', 'clipPath', 'use', 'symbol', 'text', 'tspan', 'textPath', 'animateTransform', 'animateMotion', 'set'}
PAINT = {'fill', 'stroke', 'color', 'stop-color', 'flood-color', 'lighting-color'}
OPAQUE_NAMES = set('black white red green blue yellow cyan magenta gray grey orange purple pink lime teal navy maroon olive silver aqua fuchsia currentcolor'.split())

def dump(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def h(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()

def n(x):
    v = Decimal(x)
    if not v.is_finite() or abs(v) > Decimal('1e12'):
        raise ValueError('numeric bounds')
    s = format(v, 'f')
    return '0' if not v else s.rstrip('0').rstrip('.') if '.' in s else s

def numbers(s):
    if not isinstance(s, str) or NUMBER.sub('', s).strip(' ,\t\r\n'):
        raise ValueError('nonliteral geometry')
    return [Decimal(v) for v in NUMBER.findall(s)]

def point(x, y, m, center, relative=False):
    a, b, c, d = m
    cx, cy = (0, 0) if relative else center
    return (a * (x - cx) + b * (y - cy) + cx, c * (x - cx) + d * (y - cy) + cy)

def path(s, m, center):
    ts = PATH_TOKEN.findall(s)
    if PATH_TOKEN.sub('', s).strip(' ,\t\r\n'):
        raise ValueError('path syntax')
    out = []
    i = 0
    command = None
    x = y = Decimal(0)
    sx = sy = Decimal(0)
    last_c = last_q = None
    prev = None
    counts = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2}
    while i < len(ts):
        if ts[i].isalpha():
            command = ts[i]
            i += 1
        if command is None:
            raise ValueError('path command')
        upper = command.upper()
        relative = command.islower()
        if upper == 'Z':
            out.append(['Z'])
            x, y = (sx, sy)
            last_c = last_q = None
            prev = 'Z'
            command = None
            continue
        if upper not in counts:
            raise ValueError('arc/unsupported path')
        ct = counts[upper]
        if i + ct > len(ts) or any((t.isalpha() for t in ts[i:i + ct])):
            raise ValueError('path arity')
        vs = list(map(Decimal, ts[i:i + ct]))
        i += ct
        px, py = (x, y)
        if upper == 'H':
            values = [vs[0] + x if relative else vs[0], y]
            kind = 'L'
        elif upper == 'V':
            values = [x, vs[0] + y if relative else vs[0]]
            kind = 'L'
        else:
            values = [v + (x if j % 2 == 0 else y) if relative else v for j, v in enumerate(vs)]
            kind = upper
        if upper == 'S':
            cp = (2 * x - last_c[0], 2 * y - last_c[1]) if prev in ('C', 'S') else (x, y)
            values = list(cp) + values
            kind = 'C'
        if upper == 'T':
            cp = (2 * x - last_q[0], 2 * y - last_q[1]) if prev in ('Q', 'T') else (x, y)
            values = list(cp) + values
            kind = 'Q'
        x, y = values[-2:]
        if upper == 'M':
            sx, sy = (x, y)
        last_c = tuple(values[-4:-2]) if kind == 'C' else None
        last_q = tuple(values[:2]) if kind == 'Q' else None
        transformed = []
        for j in range(0, len(values), 2):
            transformed += list(point(values[j], values[j + 1], m, center))
        out.append([kind, *map(n, transformed)])
        prev = upper
        if upper == 'M':
            command = 'l' if relative else 'L'
    return out

def canonical_svg(item, m=None, color=False, prepared=None):
    if prepared is None:
        _parse(item)
        prepared = ET.fromstring(item['code'])
    root = prepared
    nodes = list(root.iter())
    if any((_local(node.tag) in PROHIBITED or 'transform' in node.attrib or 'style' in node.attrib for node in nodes)):
        raise ValueError('context outside strict D4 subset')
    ids = {node.attrib['id']: 'id' + str(i) for i, node in enumerate(nodes) if 'id' in node.attrib}
    tree = _canonical(root, ids)
    view = numbers(root.attrib.get('viewBox', ''))
    if len(view) != 4 or view[2] <= 0 or view[2] != view[3]:
        raise ValueError('not square viewBox')
    center = (view[0] + view[2] / 2, view[1] + view[3] / 2)
    roles = {}

    def color_value(v):
        low = v.lower()
        if low in OPAQUE_NAMES or re.fullmatch('#[a-f0-9]{3}(?:[a-f0-9]{3})?', low):
            roles.setdefault(low, 'COLOR' + str(len(roles)))
            return roles[low]
        return v

    def walk(node, isroot=False):
        tag, attrs = node[:2]
        if color:
            for key in PAINT:
                if key in attrs:
                    attrs[key] = color_value(attrs[key])
        if m is not None and (not isroot):
            if tag in ('animate', 'animateTransform'):
                if attrs.get('attributeName') in {'x', 'y', 'x1', 'x2', 'y1', 'y2', 'cx', 'cy', 'rx', 'ry', 'width', 'height', 'd', 'points', 'transform'}:
                    raise ValueError('animated geometry excluded')
                if attrs.get('attributeName') in PAINT and color:
                    for key in ('from', 'to', 'values'):
                        if key in attrs:
                            attrs[key] = ';'.join((color_value(v.strip()) for v in attrs[key].split(';')))
            elif tag == 'path':
                attrs['d'] = path(attrs.get('d', ''), m, center)
            elif tag in ('polyline', 'polygon'):
                vs = numbers(attrs['points'])
                if len(vs) % 2:
                    raise ValueError('points arity')
                attrs['points'] = [list(map(n, point(vs[j], vs[j + 1], m, center))) for j in range(0, len(vs), 2)]
            elif tag == 'line':
                for xkey, ykey in (('x1', 'y1'), ('x2', 'y2')):
                    vs = point(Decimal(attrs.get(xkey, '0')), Decimal(attrs.get(ykey, '0')), m, center)
                    attrs[xkey], attrs[ykey] = map(n, vs)
            elif tag in ('circle', 'ellipse'):
                vs = point(Decimal(attrs.get('cx', '0')), Decimal(attrs.get('cy', '0')), m, center)
                attrs['cx'], attrs['cy'] = map(n, vs)
                if tag == 'ellipse' and m[0] == 0:
                    attrs['rx'], attrs['ry'] = (attrs.get('ry', '0'), attrs.get('rx', '0'))
            elif tag == 'rect':
                x, y, w, hh = [Decimal(attrs.get(k, '0')) for k in ('x', 'y', 'width', 'height')]
                corners = [point(xx, yy, m, center) for xx, yy in ((x, y), (x + w, y), (x, y + hh), (x + w, y + hh))]
                xs, ys = zip(*corners)
                attrs.update(x=n(min(xs)), y=n(min(ys)), width=n(max(xs) - min(xs)), height=n(max(ys) - min(ys)))
                if m[0] == 0 and ('rx' in attrs or 'ry' in attrs):
                    attrs['rx'], attrs['ry'] = (attrs.get('ry', attrs.get('rx', '0')), attrs.get('rx', attrs.get('ry', '0')))
            elif tag not in ('g', 'defs', 'title', 'desc', 'metadata'):
                raise ValueError('unsupported element ' + tag)
        for child in node[3]:
            walk(child)
    walk(tree, True)
    return tree
CSS_NUMBER = re.compile('([-+]?(?:\\d*\\.\\d+|\\d+))(px|%|em|rem|vw|vh|deg|rad|turn)?\\Z')

def signed(token, factor):
    """Preserve all literal digits and units; unsupported expressions never match."""
    match = CSS_NUMBER.fullmatch(token)
    if not match:
        raise ValueError('nonliteral transform')
    value = Decimal(match[1]) * factor
    return '0' if not value else n(value) + (match[2] or '')

def css_transform(tokens, matrix):
    """Conjugate literal 2D translation/rotation/scale by one global D4 map."""
    if tokens == ['none']:
        return tokens
    output = []
    index = 0
    while index < len(tokens):
        name = tokens[index]
        index += 1
        if index >= len(tokens) or tokens[index] != '(':
            raise ValueError('transform syntax')
        end = index + 1
        depth = 1
        while end < len(tokens):
            if tokens[end] == '(':
                depth += 1
            if tokens[end] == ')':
                depth -= 1
            if depth == 0:
                break
            end += 1
        if depth:
            raise ValueError('unclosed transform')
        args = [token for token in tokens[index + 1:end] if token != ',']
        index = end + 1
        a, b, c, d = matrix
        if name in ('translateX', 'translateY', 'translate', 'translate3d'):
            arity = {'translateX': (1,), 'translateY': (1,), 'translate': (1, 2), 'translate3d': (3,)}[name]
            if len(args) not in arity:
                raise ValueError('translation arity')
            if name == 'translateX':
                x, y, z = (args[0], '0', '0')
            elif name == 'translateY':
                x, y, z = ('0', args[0], '0')
            else:
                x, y, z = (args[0], args[1] if len(args) > 1 else '0', args[2] if len(args) > 2 else '0')
            xx = signed(x, a) if a else signed(y, b)
            yy = signed(x, c) if c else signed(y, d)
            output += ['translate3d', '(', xx, ',', yy, ',', signed(z, 1), ')']
        elif name in ('rotate', 'rotateZ'):
            if len(args) != 1:
                raise ValueError('rotation arity')
            output += ['rotate', '(', signed(args[0], a * d - b * c), ')']
        elif name in ('scale', 'scaleX', 'scaleY', 'scale3d'):
            arity = {'scaleX': (1,), 'scaleY': (1,), 'scale': (1, 2), 'scale3d': (3,)}[name]
            if len(args) not in arity:
                raise ValueError('scale arity')
            if name == 'scaleX':
                x, y, z = (args[0], '1', '1')
            elif name == 'scaleY':
                x, y, z = ('1', args[0], '1')
            else:
                x, y, z = (args[0], args[1] if len(args) > 1 else args[0], args[2] if len(args) > 2 else '1')
            if a == 0:
                x, y = (y, x)
            output += ['scale3d', '(', signed(x, 1), ',', signed(y, 1), ',', signed(z, 1), ')']
        else:
            raise ValueError('unsupported transform ' + name)
    return output

def canonical_css(parsed, matrix):
    """Keep complete CSS/DOM/timing/paint; change only literal 2D transforms."""
    data = copy.deepcopy(parsed)

    def walk(value):
        if isinstance(value, list):
            if len(value) == 2 and isinstance(value[0], str) and isinstance(value[1], list) and all((isinstance(v, str) for v in value[1])):
                prop, tokens = value
                if prop.endswith('transform-origin') and tokens not in (['50%', '50%'], ['center'], ['center', 'center']):
                    raise ValueError('noncenter origin')
                if prop.endswith('transform'):
                    value[1] = css_transform(tokens, matrix)
            else:
                for child in value:
                    walk(child)
        elif isinstance(value, dict):
            for child in value.values():
                walk(child)
    walk(data)
    return data

def audit(items):
    """Return candidates, never a deletion policy. Unsupported programs remain kept."""
    if not isinstance(items, list) or len(items) > 20000:
        raise ValueError('At most 20000 catalogue items required')
    css_groups = defaultdict(list)
    svg_groups = {key: defaultdict(list) for key in ('color-only', 'spatial-direction-only', 'color-and-spatial-direction')}
    errors = {'css': [], 'svg': []}
    counts = Counter()
    exclusions = []
    for index, item in enumerate(items):
        if index % 1000 == 0:
            print('Static variant audit: ' + str(index) + '/' + str(len(items)), file=sys.stderr, flush=True)
        if item.get('kind') != 'code' or item.get('sourceReview'):
            continue
        language = item.get('language')
        if language not in ('css', 'svg'):
            continue
        counts[language] += 1
        if not isinstance(item.get('code'), str) or len(item['code'].encode('utf8')) > 128 * 1024:
            errors[language].append({'id': item.get('id'), 'reason': 'code exceeds bounded text subset'})
            continue
        row = {'id': item['id'], 'sourceName': item.get('sourceName'), 'codeSha256': hashlib.sha256(item['code'].encode()).hexdigest()}
        if language == 'css':
            try:
                parsed = json.loads(css_record(item)['canonical'])
                signature, matrix = min(((h(canonical_css(parsed, m)), list(m)) for m in MATS))
                css_groups[signature].append({**row, 'canonicalD4Matrix': matrix})
            except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as error:
                errors['css'].append({'id': item['id'], 'reason': str(error)})
            continue
        if item.get('sourceName') in EXCLUDED_SOURCES:
            exclusions.append({'id': item['id'], 'reason': 'Color collection: pigment values are asset content, not disposable decoration.'})
            continue
        try:
            _parse(item)
            prepared = ET.fromstring(item['code'])
        except (ValueError, ET.ParseError) as error:
            errors['svg'].append({'id': item['id'], 'reason': str(error)})
            continue
        for color, name in ((False, 'spatial-direction-only'), (True, 'color-and-spatial-direction')):
            try:
                signature, matrix = min(((h(canonical_svg(item, m, color, prepared)), list(m)) for m in MATS))
                svg_groups[name][signature].append({**row, 'canonicalD4Matrix': matrix})
            except (ValueError, KeyError, TypeError, ArithmeticError) as error:
                if not color:
                    errors['svg'].append({'id': item['id'], 'reason': str(error)})
        try:
            svg_groups['color-only'][h(canonical_svg(item, None, True, prepared))].append(row)
        except (ValueError, KeyError, TypeError, ArithmeticError):
            pass

    def grouped(buckets):
        return [{'signature': signature, 'members': members, 'ids': [member['id'] for member in members]} for signature, members in sorted(buckets.items()) if len(members) > 1]
    glsl = audit_glsl([item for item in items if not item.get('sourceReview')])
    return {'version': 1, 'sourceExecution': False, 'browserRendering': False, 'methodology': {'css': 'Complete canonical CSS, host DOM, text, used variables, paint, triggers, frames and timing. Only one global literal 2D D4 transform may differ. Decimal arithmetic without rounding. Noncenter origins, 3D rotation, perspective and variable/calc transforms excluded. Percent travel is compared relative to each axis, not world-pixel distance.', 'svg': 'Full ordered SVG tree after exact absolute path expansion and one global D4 transform around a square viewBox center. Layering, paint, dash trajectory and timing remain exact. Direction subset excludes arcs, transforms, masks, gradients, filters, text and animated geometry. No curve sampling or raster approximation.', 'color': 'SVG opaque-paint equality roles only; no-paint, transparent, opacity, gradients, masks and color collections are not color variants. CSS recoloring is deliberately excluded because gradients and black/transparent masks encode content/visibility.', 'glsl': 'Existing bounded all-pairs token audit. Candidate axis/sign changes require analytic review of the complete transition and host defaults before policy approval.', 'limits': 'This is conservative candidate screening. Unsupported entries and changed algorithms/timing remain retained. Source-review previews are not source identity evidence.'}, 'coverage': dict(counts), 'cssDirectionGroups': grouped(css_groups), 'svgGroups': {name: grouped(buckets) for name, buckets in svg_groups.items()}, 'excludedColorCollections': exclusions, 'unsupportedDirection': errors, 'glsl': glsl}

def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', type=Path, default=ROOT / 'data/catalog.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.catalog.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('Catalogue exceeds 256 MiB limit')
    raw = args.catalog.read_bytes()
    catalog = json.loads(raw)
    result = audit(catalog['items'])
    result['catalogSha256'] = hashlib.sha256(raw).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'cssDirectionGroups': len(result['cssDirectionGroups']), 'svgGroups': {name: len(groups) for name, groups in result['svgGroups'].items()}, 'coverage': result['coverage']}))
if __name__ == '__main__':
    main()
