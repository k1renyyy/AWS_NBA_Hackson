"""Small, explicit contract for human-led keyframe annotation."""
import re


def parse_notes(text):
    """Each frame starts with [12.500s]; preserve all human text verbatim."""
    marks = list(re.finditer(r'^\[(\d+(?:\.\d{1,3})?)s\]\s*$', text, re.M))
    if not marks:
        raise ValueError('Use [12.500s] on its own line before each keyframe description')
    context = text[:marks[0].start()].strip()
    frames = []
    for i, mark in enumerate(marks):
        stamp = round(float(mark[1]) * 1000)
        note = text[mark.end():marks[i + 1].start() if i + 1 < len(marks) else len(text)].strip()
        if not note or (frames and stamp <= frames[-1]['source_ms']):
            raise ValueError('Keyframes need nonempty notes and strictly increasing times')
        frames.append({'id': f'kf-{i + 1:03}', 'source_ms': stamp, 'human_note': note})
    return {'context': context, 'keyframes': frames}


# Coordinates are image-relative ground/contact points, not metric court tracking.
MODEL_CONTRACT = '''Return one JSON object with exactly this structure:
{"keyframes":[{"id":"kf-001","source_ms":12500,
"state":{"summary":"中文整体状态","ball_handler_id":"A1 or null","shooter_id":null,
"attack_direction":"left|right|up|down|unknown"},
"players":[{"id":"A1","team":"offense|defense","label":"人名或角色",
"action":"中文动作","court_position":"大致球场位置",
"visibility":"visible|occluded|offscreen|unknown",
"frame_xy":[0.5,0.5],"move_to_xy":null,
"position_source":"human|visual_supplement|unknown",
"features":[{"description":"数据特征，允许定性","reference":"人工提供的数据来源；未提供则写未提供"}]}],
"supplements":[{"field":"被补充的字段","reason":"画面依据与必要性"}]}]}
Every frame must account for all 10 players (A1..A5 offense, D1..D5 defense).
IDs identify people, never change with roles; do not invent names. frame_xy is a
normalized [x,y] foot/contact point in the full original image, origin top-left.
move_to_xy is a normalized image endpoint, only when movement is supported.
Coordinates need only indicate approximate image regions, not exact foot pixels.
Occluded, airborne or uncertain contact points may use null even if the body is visible.
Unknown/offscreen positions use null, never guess; court_position must still
report the human approximate position or explicitly say unknown. Human descriptions
and qualitative features have priority; do not fabricate numeric statistics.
'''


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _point(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(v) in (int, float) and 0 <= v <= 1 for v in value))


def validate_analysis(value, notes):
    frames = value.get('keyframes') if isinstance(value, dict) else None
    if not isinstance(frames, list) or len(frames) != len(notes['keyframes']):
        raise ValueError('Keyframe count differs from human input')
    ids = {f'{side}{i}' for side in ('A', 'D') for i in range(1, 6)}
    for frame, original in zip(frames, notes['keyframes']):
        if frame.get('id') != original['id'] or type(frame.get('source_ms')) is not int or frame['source_ms'] != original['source_ms']:
            raise ValueError('Claude changed keyframe identity/time')
        players, state = frame.get('players'), frame.get('state', {})
        if not isinstance(players, list) or len(players) != 10 or {p.get('id') for p in players} != ids:
            raise ValueError('Each keyframe must account for A1..A5 and D1..D5 exactly once')
        if not _text(state.get('summary')) or state.get('attack_direction') not in {'left','right','up','down','unknown'}:
            raise ValueError('Missing frame state or attack direction')
        for role in ('ball_handler_id', 'shooter_id'):
            if role not in state or state[role] is not None and state[role] not in ids:
                raise ValueError('Unknown state actor')
        for p in players:
            if p.get('team') != ('offense' if p['id'].startswith('A') else 'defense'):
                raise ValueError('Player ID/team mismatch')
            if not all(_text(p.get(k)) for k in ('label','action','court_position')):
                raise ValueError('Player label, action and court position are required')
            if p.get('visibility') not in {'visible','occluded','offscreen','unknown'}:
                raise ValueError('Invalid visibility')
            if p.get('position_source') not in {'human','visual_supplement','unknown'}:
                raise ValueError('Missing position provenance')
            for key in ('frame_xy','move_to_xy'):
                if key not in p or p[key] is not None and not _point(p[key]):
                    raise ValueError('Invalid normalized image coordinate')
            if p['position_source'] == 'unknown' and p['frame_xy'] is not None:
                raise ValueError('Unknown position must not produce a marker')
            if p['move_to_xy'] is not None and p['frame_xy'] is None:
                raise ValueError('Movement needs a start point')
            if not isinstance(p.get('features'), list) or any(not all(_text(f.get(k)) for k in ('description','reference')) for f in p['features']):
                raise ValueError('Features require descriptions and references')
        if not isinstance(frame.get('supplements'), list) or any(not all(_text(s.get(k)) for k in ('field','reason')) for s in frame['supplements']):
            raise ValueError('Supplements need field and reason')


def validate_review(review, frame_ids):
    if not isinstance(review, dict) or type(review.get('approved')) is not bool or not isinstance(review.get('issues'), list):
        raise ValueError('Invalid review response')
    for issue in review['issues']:
        if issue.get('frame_id') not in frame_ids or not all(_text(issue.get(k)) for k in ('field','reason')):
            raise ValueError('Review issue needs a frame, field and reason')
    required = {'human_fidelity','identity','positions','actions_state','features'}
    checks = review.get('checks')
    if not isinstance(checks, dict) or set(checks) != required or any(type(v) is not bool for v in checks.values()):
        raise ValueError('Review must explicitly check all five dimensions')
    if review['approved'] and (review['issues'] or not all(checks.values())):
        raise ValueError('Review cannot approve unresolved issues')
