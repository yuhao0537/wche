# -*- coding: utf-8 -*-
"""中文指令 → 动作序列路由 v2（纯 Python，毫秒级）
- 动作库：clip_library.CLIP_SPECS（28 个 clip）
- 支持：连句（"蹲下然后跳起来挥挥手"）、数量（"做五个俯卧撑"）、姿态状态机自动过渡
  例：趴着时说「做俯卧撑」→ 直接 pushup；蹲着时说 → stand_up → get_down → pushup×N
演示: python action_router.py "蹲地上" "做俯卧撑" "挥挥手" "蹲下然后跳起来挥挥手"
      python action_router.py --json "做五个俯卧撑"
"""
import re
import sys
import json

from clip_library import CLIP_SPECS, FPS

# 关键词 → 语义动作（全局按长度降序匹配 + 占位，避免「俯卧撑」被「俯卧」抢）
KEYS = [
    # 地面 / 姿态
    ('kneel_both', ['双膝跪地', '双膝跪下', '双膝下跪', '双膝跪', 'kneel both']),
    ('kneel',      ['单膝跪地', '单膝跪下', '单膝下跪', '单膝跪', '跪地', '跪下', '下跪', 'kneel']),
    ('sit',        ['坐在地上', '坐地上', '坐地', '坐下', '请坐', '坐', 'sit down', 'sit']),
    ('lie_down',   ['躺在地上', '躺地上', '平躺', '仰躺', '躺下', '躺', 'lie down', 'lie']),
    ('get_down',   ['趴在地上', '趴地上', '趴下', '趴地', '趴着', '趴一会', '俯卧', 'get down', 'prone']),
    ('squat',      ['蹲在地上', '蹲地上', '蹲下', '蹲一下', '下蹲', '蹲', 'squat']),
    ('pushup',     ['俯卧撑', '撑起来', 'push up', 'pushup']),
    ('situp',      ['仰卧起坐', 'sit up', 'situp']),
    ('up',         ['站起来', '站起', '起身', '起立', '站好', 'stand up', 'get up', '起来']),
    ('rest',       ['待机', '休息', '别动了', '别动', 'stop', 'idle']),
    # 站立手势 / 表情
    ('wave_both',  ['双手挥', '两只手挥', '双手招手', '双手打招呼', '双手拜拜', 'wave both']),
    ('wave',       ['挥挥手', '挥手', '招招手', '招手', '打个招呼', '打招呼', '拜拜', '再见', 'wave', 'hello']),
    ('nod',        ['点点头', '点头', 'nod']),
    ('shake_head', ['摇摇头', '摇头', 'shake head']),
    ('bow',        ['鞠个躬', '鞠躬', '弯个腰', '弯腰', '行礼', 'bow']),
    ('salute',     ['敬个礼', '敬礼', 'salute']),
    ('clap',       ['鼓鼓掌', '鼓掌', '拍拍手', '拍手', 'clap']),
    ('point',      ['指前面', '指向前', '指向', '指着', '指人', 'point', '指']),
    ('stretch',    ['伸个懒腰', '伸懒腰', '伸展', 'stretch']),
    ('shrug',      ['摊摊手', '摊手', '耸耸肩', '耸肩', '无奈', 'shrug']),
    ('think',      ['思考', '托腮', '想想', '沉思', 'think']),
    ('cheer',      ['欢呼', '加油', 'cheer']),
    ('jump',       ['跳起来', '跳一下', '蹦一下', '蹦起来', '跳', '蹦', 'jump']),
]

GESTURES = {'wave', 'wave_both', 'nod', 'shake_head', 'bow', 'salute', 'clap',
            'point', 'stretch', 'shrug', 'think', 'cheer'}
REPEATABLE = {'pushup', 'situp', 'jump'}          # 支持「N 个/N 下」计数
ALL_ACTIONS = GESTURES | {'squat', 'kneel', 'kneel_both', 'sit', 'lie_down', 'get_down',
                          'pushup', 'situp', 'up', 'rest', 'jump'}

CN = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
NUM = r'(?:\d+|[一二两三四五六七八九十]+)'
QUANT = r'(?:个|下|次|遍|组|回)'
PREFIX_RE = re.compile(r'(' + NUM + r')\s*' + QUANT + r'?\s*$')
SUFFIX_RE = re.compile(r'^\s*(' + NUM + r')\s*' + QUANT + r'+')


def _to_int(s):
    if s.isdigit():
        return int(s)
    if s == '十':
        return 10
    if '十' in s:
        a, b = s.split('十', 1)
        return (CN.get(a, 1) if a else 1) * 10 + (CN.get(b, 0) if b else 0)
    return CN.get(s, 0)


def parse(text):
    """返回 [(action, count_or_None), ...]，按出现顺序；同义词全局按长度降序 + 占位"""
    low = text.lower()
    tmp = low
    hits = []
    pairs = sorted(((k, n) for n, kws in KEYS for k in kws), key=lambda x: -len(x[0]))
    for k, n in pairs:
        idx = tmp.find(k)
        if idx < 0:
            continue
        end = idx + len(k)
        tmp = tmp[:idx] + ' ' * len(k) + tmp[end:]
        cnt = None
        if n in REPEATABLE:
            m = PREFIX_RE.search(low[:idx])
            if not m:
                m = SUFFIX_RE.match(low[end:])
            if m:
                v = _to_int(m.group(1))
                if v > 0:
                    cnt = min(v, 50)
        hits.append((idx, n, cnt))
    hits.sort(key=lambda x: x[0])
    return [(n, c) for _, n, c in hits]


UP_FROM = {'squat': 'stand_up', 'kneel1': 'kneel_up', 'kneel2': 'kneel_both_up',
           'sit': 'rise', 'prone': 'get_up', 'supine': 'get_up_back'}


def _to_stand(p, out):
    if p in UP_FROM:
        out.append(UP_FROM[p])
        return 'stand'
    return p


def route(actions, posture='stand'):
    """动作列表 + 当前姿态 → (clip 序列, 结束姿态)。自动补过渡，不出现穿模跳变"""
    out = []
    p = posture
    last_gesture = None
    for a, cnt in actions:
        if a in GESTURES:
            p = _to_stand(p, out)
            if a == last_gesture:          # 「挥手打招呼」这类同义叠词只做一次
                continue
            out.append(a)
            last_gesture = a
            continue
        last_gesture = None
        if a == 'up':
            p = _to_stand(p, out)
        elif a == 'rest':
            p = _to_stand(p, out)
            out.append('rest')
        elif a == 'squat':
            if p != 'squat':
                p = _to_stand(p, out)
                out.append('squat')
                p = 'squat'
        elif a == 'kneel':
            if p != 'kneel1':
                p = _to_stand(p, out)
                out.append('kneel')
                p = 'kneel1'
        elif a == 'kneel_both':
            if p != 'kneel2':
                p = _to_stand(p, out)
                out.append('kneel_both')
                p = 'kneel2'
        elif a == 'sit':
            if p != 'sit':
                p = _to_stand(p, out)
                out.append('sit')
                p = 'sit'
        elif a == 'lie_down':
            if p != 'supine':
                p = _to_stand(p, out)
                out.append('lie_down')
                p = 'supine'
        elif a == 'get_down':
            if p != 'prone':
                p = _to_stand(p, out)
                out.append('get_down')
                p = 'prone'
        elif a == 'pushup':
            n = cnt or 2
            if p != 'prone':
                p = _to_stand(p, out)
                out.append('get_down')
                p = 'prone'
            out += ['pushup'] * n
        elif a == 'situp':
            n = cnt or 2
            if p == 'supine':
                out += ['situp'] * n
            else:
                p = _to_stand(p, out)
                out += ['lie_down'] + ['situp'] * n + ['get_up_back']
                p = 'stand'
        elif a == 'jump':
            n = cnt or 1
            p = _to_stand(p, out)
            out += ['jump'] * n
        elif a in GESTURES:
            p = _to_stand(p, out)
            out.append(a)
        else:
            raise ValueError('unknown action: %s' % a)
    return out, p


def plan_text(text, posture='stand'):
    """单句规划：返回 {actions, clips, seconds, posture}"""
    actions = parse(text)
    clips, posture2 = route(actions, posture)
    sec = round(sum(CLIP_SPECS[c][1] for c in clips) / FPS, 2)
    return {
        'text': text,
        'actions': [{'action': a, 'count': c} for a, c in actions],
        'clips': clips,
        'seconds': sec,
        'posture': posture2,
    }


def fmt_action(a, c):
    return f'{a}×{c}' if c else a


if __name__ == '__main__':
    args = sys.argv[1:]
    as_json = '--json' in args
    args = [a for a in args if a != '--json']
    cmds = args or ['蹲地上', '做俯卧撑', '挥挥手', '蹲下然后跳起来挥挥手', '站起来', '躺下', '做五个俯卧撑']
    posture = 'stand'
    for c in cmds:
        actions = parse(c)
        seq, posture = route(actions, posture)
        dur = round(sum(CLIP_SPECS[x][1] for x in seq) / FPS, 2)
        if as_json:
            print(json.dumps({'text': c, 'actions': [{'action': a, 'count': n} for a, n in actions],
                              'clips': seq, 'seconds': dur, 'posture': posture}, ensure_ascii=False))
        else:
            acts = '[' + ', '.join(fmt_action(a, n) for a, n in actions) + ']'
            print(f'「{c}」 → {acts} → {seq}  ({dur}s, posture={posture})')
