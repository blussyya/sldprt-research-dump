"""Compare checked CMgr custom properties with their own configuration XML."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree as ET

from fixtures import inputs

root, maps, scripts, helpers, output = map(Path, sys.argv[1:])
sys.path[:0] = [str(scripts.resolve()/f'EXP{n}') for n in (585, 191)]
from manager import headers, manager
from manager_property_lists import ERRORS, LABEL, LIST, rows, u32, wide

xml_path = re.compile(r'(?:^|/)Config-(\d+)-Properties\.xml$')
control_offsets = (-12, -10, -8, -6, -4, -2)


def local(tag):
    return tag.rsplit('}', 1)[-1]


def values(element, parent=''):
    tag = local(element.tag)
    name = parent + tag
    if len(element):
        for child in element:
            yield from values(child, name + '>')
    else:
        yield name, element.text or ''


def xml_properties(streams):
    found = defaultdict(lambda: defaultdict(list))
    for stream in streams:
        hit = xml_path.search(stream['name'])
        if hit is None:
            continue
        cfg = int(hit[1])
        try:
            tree = ET.fromstring(stream['data'])
        except ET.ParseError:
            continue
        for section in tree.iter():
            if local(section.tag) != 'propertySection' or section.get('name') != 'UserDefinedProperties':
                continue
            for prop in section:
                role = local(prop.tag)
                name = prop.get('name')
                if role not in ('property', 'propertyNameDictionaryElement') or not name or not prop.get('pid'):
                    continue
                record = (role, int(prop.get('pid')), tuple(y for e in prop for y in values(e)))
                found[cfg][name].append(record)
    return found


with lzma.open(helpers, 'rt') as fh:
    offsets = {r['file']:r for r in json.load(fh)['rows']}
counts, fields, proof = Counter(), defaultdict(Counter), []
for fixture in inputs(root, maps):
    ss = {s['type']:s for s in fixture['streams']}
    if 'CMgr' not in ss or 'CMgrHdr2' not in ss:
        continue
    cmgr = ss['CMgr']
    b = cmgr['data']
    try:
        known = {r[4]:r[6] for r in headers(ss['CMgrHdr2']['data'], fixture['version'])[0]}
        nodes = manager(b)
    except ERRORS:
        continue
    xmls = xml_properties(fixture['streams'])
    if not xmls:
        continue
    checked_helpers = defaultdict(dict)
    known_helper = offsets.get(fixture['sha'])
    if known_helper:
        cnfg = fixture['streams'][known_helper['stream']]['data']
        for prop in known_helper['properties']:
            _, name = wide(cnfg, prop['nameAt'])
            checked_helpers[prop['config']][name] = prop['pid']
    for match in LIST.finditer(b):
        if b[match.start()-len(LABEL):match.start()] != LABEL:
            continue
        p = match.end()
        n = u32(b, p)
        if not n:
            continue
        try:
            spans, table, _ = rows(b, p+4, n)
        except ERRORS:
            continue
        previous = [node for node in nodes if node[0] < match.start()]
        if not previous:
            continue
        owner = previous[-1]
        cfg = owner[3]
        if known.get(cfg) != owner[4] or cfg not in xmls:
            continue
        counts['boundedTablesWithOwnXml'] += 1
        counts['boundedRows'] += len(table)
        name_offsets = [a for a, _, role in spans if role == 'propertyName']
        word_offsets = [a for a, _, role in spans if role == 'firstPropertyWordUnknown']
        for j, (name, _, first, second, _) in enumerate(table):
            records = xmls[cfg].get(name, ())
            actual_ids = {pid for role,pid,_ in records if role == 'property'}
            dict_ids = {pid for role,pid,_ in records if role == 'propertyNameDictionaryElement'}
            ids = actual_ids & dict_ids
            if not ids:
                continue
            at, after = name_offsets[j], word_offsets[j]
            seen_values = defaultdict(set)
            for role, _, tree_values in records:
                if role == 'property':
                    for k,v in tree_values:
                        seen_values[k].add(v)
            value_flags = {}
            for field, texts in sorted(seen_values.items()):
                a, z = first in texts, second in texts
                value_flags[field] = [a,z]
                fields[field]['compared'] += 1
                fields[field]['first'] += a
                fields[field]['second'] += z
                fields[field]['firstOnly'] += a and not z
                fields[field]['secondOnly'] += z and not a
            candidate_words = {'afterFirst0':after, 'afterFirst4':after+4}
            if j:
                candidate_words.update({f'beforeName{dx}':at+dx for dx in control_offsets})
            id_hits = [label for label,q in candidate_words.items() if u32(b,q) in ids]
            counts['matchedNameAndDictionary'] += 1
            counts['matchedWordComparisons'] += len(candidate_words)
            for k in id_hits:
                counts[k+'Match'] += 1
            helper = checked_helpers[cfg].get(name)
            counts['checkedHelperOverlap'] += helper is not None
            counts['helperMatchesXmlId'] += helper is not None and helper in ids
            siblings = {c:s[name] for c,s in xmls.items() if c != cfg and name in s}
            counts['matchingSiblingNames'] += bool(siblings)
            own_top = seen_values.get('lpstr', set())
            sibling_top = {v for recs in siblings.values() for role, _, vs in recs
                           if role == 'property' for k,v in vs if k == 'lpstr'}
            counts['firstOnlyOwnComparedWithSibling'] += first in own_top and bool(sibling_top) and first not in sibling_top
            counts['secondOnlyOwnComparedWithSibling'] += second in own_top and bool(sibling_top) and second not in sibling_top
            proof.append(dict(file=fixture['sha'], stream=cmgr['id'], code=fixture['version'],
                              nameAt=at, firstWordAt=after, config=cfg, xmlFields=value_flags,
                              sameSavedText=first==second, matchingIdWords=id_hits,
                              hasCheckedHelper=helper is not None))
proof.sort(key=lambda row:(row['file'],row['stream'],row['nameAt']))
output.write_text(json.dumps(dict(counts=counts, fields=fields, rows=proof), separators=(',',':'))+'\n')
