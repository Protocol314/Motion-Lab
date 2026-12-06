"""Exact source-member dispatch for independently drawn, reviewed Takayu studies."""
from . import takayu_reviewed_a, takayu_reviewed_b, takayu_reviewed_c

PARTITIONS = (takayu_reviewed_a, takayu_reviewed_b, takayu_reviewed_c)


def validate_bindings(groups):
    expected = {row['key']: set(row['memberIds']) for row in groups}
    actual = {}
    for module in PARTITIONS:
        if set(module.BINDINGS) != set(module.STUDY_KEYS):
            raise ValueError('Reviewed partition key contract changed')
        for key, members in module.BINDINGS.items():
            if key in actual or len(members) != len(set(members)):
                raise ValueError('Duplicate reviewed study/member dispatch')
            actual[key] = set(members)
    if actual != expected:
        raise ValueError('Explicit preview bindings must cover every study and source member exactly')


def diagram(title, key, source_id, asset_type, effects, components):
    for module in PARTITIONS:
        if key in module.STUDY_KEYS:
            if source_id not in module.BINDINGS[key]:
                raise ValueError('Preview source does not belong to this study')
            return module.render(title, key, source_id, asset_type, effects, components)
    raise ValueError('No reviewed preview contract for this study')
