# -*- coding: utf-8 -*-
"""战场模式 v2：历史向指挥部简报 / 连长公屏战况 / 连队全灭改编 / 指挥部实时命令"""
import time

PLUGIN = {'name': 'war_mode'}

MAP_FACTION = {
 '阿爾貢森林': ('美軍', '德軍'), '亞眠': ('英軍', '德軍'), '西奈沙漠': ('鄂圖曼', '英軍'),
 '蘇瓦松': ('法軍', '德軍'), '凡爾登高地': ('法軍', '德軍'), '法奧堡壘': ('法軍', '德軍'),
 '蒙特格拉帕': ('義軍', '奧匈'), '聖康坦疤痕': ('英軍', '德軍'), '尼維爾之夜': ('法軍', '德軍'),
 '加利西亞': ('俄軍', '奧匈'), '沃爾加河畔': ('紅軍', '白軍'), '察里津': ('紅軍', '白軍'),
 '阿爾比恩': ('英軍', '德軍'), '赫爾戈蘭灣': ('英軍', '德軍'), '索姆河': ('英軍', '德軍'),
 '帕斯尚爾': ('英軍', '德軍'), '卡波雷托': ('義軍', '奧匈'), '阿奇巴巴': ('英軍', '鄂圖曼'),
 '布魯姆': ('俄軍', '奧匈'), '河口': ('英軍', '鄂圖曼'),
}


MAP_FACTION.update({
 '凡爾登高地': ('法軍', '德軍'), '舞廳': ('美軍', '德軍'), '阿爾比恩': ('德軍', '俄軍'),
 '赫爾戈蘭灣': ('英軍', '德軍'), '蘇瓦松': ('法軍', '德軍'), '帕斯尚爾': ('英軍', '德軍'),
 '索姆河': ('英軍', '德軍'), '卡波雷托': ('義軍', '奧匈'), '察里津': ('紅軍', '白軍'),
 '沃爾加河畔': ('紅軍', '白軍'), '加利西亞': ('俄軍', '奧匈'), '阿奇貝': ('英軍', '鄂圖曼'),
 '聖康坦疤痕': ('德軍', '英軍'), '亞眠': ('英軍', '德軍'), '阿爾貢森林': ('美軍', '德軍'),
 '法歐堡': ('英軍', '鄂圖曼'), '西奈沙漠': ('鄂圖曼', '英軍'), '蘇伊士': ('鄂圖曼', '英軍'),
 '蒙特格拉帕': ('義軍', '奧匈'), '河口': ('英軍', '鄂圖曼'), '布魯姆': ('英軍', '德軍'),
})

OBJ = ['奪取敵軍陣地', '突破敵軍防線', '堅守現有陣地', '清除敵軍火力點', '佔領制高點', '切斷敵軍補給線']

LONG_INTRO = [
    '指揮部：{f}各部隊注意，本日作戰目標——{obj}。按預定時間發起，不得擅自提前。',
    '指揮部：全線展開。{f}的弟兄們，{obj}，把敵人從陣地上趕出去。',
    '指揮部：炮火準備完畢。{f}各營由第一線發起突擊，目標：{obj}。',
    '指揮部：傷亡數字不要瞞報，但陣地不能丟。{obj}，天黑前必須有結果。',
    '指揮部：後方補給只夠一次大規模突擊。{f}全軍壓上，{obj}。',
]
DEF_INTRO = {
    '德軍': ['指揮部：依托塹壕死守，機槍封住無人區，把英國佬放近了再打。',
            '指揮部：把預備隊藏在反斜面，敵軍炮擊一停就回陣地。',
            '指揮部：每一條塹壕都要反覆爭奪，寸土不讓。'],
    '英軍': ['指揮部：保持戰線完整，機槍組佔住制高點，等炮火延伸後再反衝。',
            '指揮部：把沙袋補上，鐵絲網拉緊，別讓他們摸到塹壕邊。',
            '指揮部：傷員先撤，彈藥省著用，撐到天黑就是勝利。'],
    '法軍': ['指揮部：一步也不能退，這裡後面就是凡爾登。',
            '指揮部：各連交替掩護，把德軍擋在鐵絲網外面。',
            '指揮部：75 炮壓制敵軍集結點，步兵守住現有塹壕。'],
    '美軍': ['指揮部：守住陣地，步槍掩護機槍，別讓他們衝過來。',
            '指揮部：我們剛到，先把防線站穩，彈藥清點一下。'],
    '鄂圖曼': ['指揮部：依托山脊和坑道層層阻擊，把他們耗死在開闊地。',
              '指揮部：節約彈藥，等他們走近了再打。'],
    '義軍': ['指揮部：守住山脊和山口，別讓奧匈人爬上側翼。',
            '指揮部：山地部隊交替掩護，炮火覆蓋敵軍集結點。'],
    '奧匈': ['指揮部：鞏固防線，預備隊待命，準備反擊。',
            '指揮部：各民族部隊守住各自地段，別讓俄國人突破一點。'],
    '俄軍': ['指揮部：堅守現有陣地，騎兵待命側擊敵軍翼側。',
            '指揮部：敵人衝鋒時，機槍和霰彈炮一齊開火。'],
    '紅軍': ['指揮部：守住陣地和渡口，工人武裝起來，沒有退路。',
            '指揮部：政委帶頭，把白匪擋在河對岸。'],
    '白軍': ['指揮部：固守要點，騎兵機動支援，等待援軍。',
            '指揮部：各營聽從統一指揮，別讓紅軍突破一點。'],
}
HQ_NAME = {
 '德軍': '德意志帝國最高統帥部', '英軍': '英國遠征軍司令部', '法軍': '法國總司令部',
 '美軍': '美國遠征軍司令部', '鄂圖曼': '鄂圖曼帝國陸軍部', '義軍': '意大利最高統帥部',
 '奧匈': '奧匈帝國最高統帥部', '俄軍': '俄羅斯帝國總司令部', '紅軍': '革命軍事委員會',
 '白軍': '志願軍司令部',
}

HQ_INTRO = {
 '德軍': ['突擊群按預定路線滲透，繞過敵軍強點', '本日以風暴突擊隊為前鋒，火力組跟進',
         '炮兵短促急襲後步兵立即推進', '各部隊保持無線電靜默，按時發起'],
 '英軍': ['以排為單位逐段推進，火力與機動交替', '路易斯機槍組先佔制高點',
         '炮火延伸後步兵跟進，保持戰線完整', '各連按預定分界線推進，勿越界'],
 '法軍': ['炮兵準備完成後步兵突擊', '以火力壓制為主，減少無謂傷亡', '殖民地部隊從側翼包抄', '75 毫米炮集中火力', '守住凡爾登，一步不退', '阿爾及利亞步兵頂上去', '把預備隊留到最後一刻',
         '逐點爭奪，攻下後立即構築工事', '預備隊待命，視戰況投入'],
 '美軍': ['步槍掩護，機槍壓制，分隊包抄', '按預定時間表推進，勿擅自脫離',
         '火力組先行，突擊組跟進', '保持通訊，發現敵情立即回報'],
 '鄂圖曼': ['依托地形層層阻擊', '集中火力封鎖通道', '游擊擾敵後方補給線', '各部隊節約彈藥'],
 '義軍': ['山地部隊沿山脊推進', '避開正面強攻，攀爬側翼', '炮兵掩護，步兵跟進', '保持與友鄰聯繫'],
 '奧匈': ['鞏固防線，節節抵抗', '炮兵壓制敵軍集結', '預備隊待命，準備反擊', '各部隊堅守陣地'],
 '俄軍': ['以兵力優勢壓上', '騎兵側擊敵軍翼側', '堅守至援軍到達', '集中火力突破一點'],
 '紅軍': ['集中兵力突破一點', '政治委員帶頭衝鋒', '節約彈藥，近戰解決', '工人階級武裝起來'],
 '白軍': ['固守要點', '騎兵機動支援', '保持預備隊', '各部隊聽從統一指揮'],
}

LEADER_REPORT = {
 '德軍': ['報告：突擊群已突入敵軍陣地', '報告：火力組壓制完成，請求推進', '報告：遭遇機槍點，請求炮火'],
 '英軍': ['報告：我連推進至預定分界線', '報告：機槍組已佔領制高點', '報告：請求炮火延伸'],
 '法軍': ['報告：炮兵準備完畢，請求突擊', '報告：陣地已構築完成', '報告：傷亡過半，請求預備隊', '報告：阿爾及利亞連已就位', '報告：75 炮已校準', '報告：德軍在我們正面集結', '報告：請求延長炮火準備', '報告：凡爾登我們不會退'],
 '美軍': ['報告：分隊包抄完成', '報告：遭遇抵抗，請求火力支援', '報告：已拿下目標，正在鞏固'],
 '鄂圖曼': ['報告：通道已封鎖', '報告：敵軍攻勢被阻', '報告：彈藥不足，請求補給'],
 '義軍': ['報告：已佔領山脊', '報告：側翼攀爬成功', '報告：請求炮火掩護'],
 '奧匈': ['報告：防線穩固', '報告：敵軍集結，請求炮火', '報告：預備隊準備完畢'],
 '俄軍': ['報告：已壓上敵軍陣地', '報告：騎兵已出動', '報告：堅守待援'],
 '紅軍': ['報告：突擊隊已突破', '報告：彈藥節約使用', '報告：請求預備隊'],
 '白軍': ['報告：據點仍在我手', '報告：騎兵已就位', '報告：請求支援'],
}

SOLDIER_LINES = [
]
ORDERS_LONG = [
 '指揮部命令：{company}連向{flag}推進，其餘各連火力掩護，不得擅自脫離。',
 '指揮部：敵軍於{flag}方向集結，{company}連立即前往阻擊，其餘部隊鞏固陣地。',
 '指揮部：我軍傷亡過大，各連轉入防禦，構築工事，準備迎擊敵軍反撲。',
 '指揮部：{company}連傷亡過半，預備隊立即投入，穩住{flag}方向防線。',
]
ORDERS = {
 'low': ['傷亡過大，各部隊轉入防禦，堅守現有陣地', '預備隊立即投入，穩住防線', '節約彈藥，準備近戰'],
 'lose': ['敵軍已佔據多數據點，各連立即反擊{flag}', '奪回{flag}，不惜代價', '集中兵力，先奪回{flag}'],
 'win': ['鞏固現有陣地，防止敵軍反撲', '各連按預定計畫推進', '保持壓力，勿給敵軍喘息'],
}

_state = {}

def _command(ctx, text):
    ctx.command(text)


RANKS = {
 '德軍': ['少尉', '中尉', '上尉', '士官長', '中士'],
 '英軍': ['少尉', '中尉', '上尉', '軍士長', '下士'],
 '法軍': ['少尉', '中尉', '上尉', '軍士長', '下士'],
 '美軍': ['少尉', '中尉', '上尉', '上士', '下士'],
 '鄂圖曼': ['少尉', '中尉', '上尉', '軍士長', '下士'],
 '義軍': ['少尉', '中尉', '上尉', '軍士長', '下士'],
 '奧匈': ['少尉', '中尉', '上尉', '士官長', '下士'],
 '俄軍': ['少尉', '中尉', '上尉', '士官', '下士'],
 '紅軍': ['指揮員', '政治委員', '班長', '副班長'],
 '白軍': ['少尉', '中尉', '上尉', '士官長'],
 '塞軍': ['少尉', '中尉', '上尉', '士官'],
 '保軍': ['少尉', '中尉', '上尉', '士官'],
}

def _leader_label(ctx, idx):
    fac = (ctx.cfg.get('_faction') or '')
    ranks = RANKS.get(fac, ['上尉', '中尉', '軍士長'])
    info = _state.get('leader_info', {}).get(idx)
    if info:
        comp, rank = info
        return '%s %s·%s' % (comp, rank, ctx.name_of(idx))
    return ctx.name_of(idx)

def _soldier_label(ctx, idx):
    comp = _state.get('soldier_comp', {}).get(idx)
    if comp:
        return '%s 士兵·%s' % (comp, ctx.name_of(idx))
    return ctx.name_of(idx)

OFFICER_RANKS = {'紅軍': ['指揮員', '政治委員', '營指揮員'], '德軍': ['少尉', '中尉', '上尉', '中校'], '英軍': ['少尉', '中尉', '上尉', '少校'], '法軍': ['少尉', '中尉', '上尉', '上校'], '美軍': ['少尉', '中尉', '上尉', '少校'], '鄂圖曼': ['少尉', '中尉', '上尉', '少校'], '義軍': ['少尉', '中尉', '上尉', '少校'], '奧匈': ['少尉', '中尉', '上尉', '少校'], '俄軍': ['少尉', '中尉', '上尉', '上校'], '白軍': ['少尉', '中尉', '上尉', '上校'], '塞軍': ['少尉', '中尉', '上尉', '少校'], '保軍': ['少尉', '中尉', '上尉', '少校']}
NCO_RANKS = ['中士', '上士', '軍士長', '班長']
ENLISTED_RANKS = ['列兵', '上等兵', '一等兵']

ATK_W = ('衝', '攻', '推進', '突破', '前進', '壓上', '奪', '拿下')
DEF_W = ('守', '退', '撤', '防', '阻擊', '頂住', '掩護後方')

def _side_ok(ctx, txt):
    side = ctx.cfg.get('force_side') or ctx.cfg.get('_side')
    if side == 'atk' and any(w in txt for w in DEF_W):
        return False
    if side == 'def' and any(w in txt for w in ATK_W):
        return False
    return True

def pick_side(ctx, pool):
    pool = list(pool)
    for _ in range(10):
        c = ctx.pick(pool)
        if _side_ok(ctx, c):
            return c
    return ctx.pick(pool)


def _mode_lines(ctx):
    m = ctx.cfg.get('_mode')
    if m == 'conquest':
        return CONQ_SOLDIER
    if m == 'ops':
        return OPS_SOLDIER
    return []

def _squad_label(ctx, idx):
    comp = _state.get('soldier_comp', {}).get(idx) or '第1連'
    rank = ctx.rnd.choice(['中士', '下士', '上等兵'])
    return '%s 班長·%s' % (comp, ctx.name_of(idx))

SQUAD_LINES = [
 '我這一班跟我走，別掉隊',
 '機槍手压住左邊，其他人跟我上',
 '兩個人一組，別擠在一起',
 '前面有動靜，都低著頭',
 '彈藥不夠的舉手，我這還有',
 '跟著我，別亂跑',
 '我數三下就衝，聽我口令',
 '傷員先抬下去，我們頂著',
 '把那個火力點打掉',
 '別戀戰，佔了點就走',
]

def _pick_leaders(ctx):
    ids = list(ctx.app.name_map.keys()) or [0]
    picks = ctx.rnd.sample(ids, min(5, len(ids)))
    fac = (ctx.cfg.get('_faction') or '')
    ranks = RANKS.get(fac, ['上尉', '中尉', '軍士長'])
    info = {}
    comps = ['第1連', '第2連', '第3連', '第4連', '第5連']
    officers = OFFICER_RANKS.get(fac, ['少尉', '中尉', '上尉'])
    for i, idx in enumerate(picks):
        info[idx] = (comps[i % len(comps)], officers[i % len(officers)])
    _state['leader_info'] = info
    _state['soldier_comp'] = {i: comps[i % len(comps)] for i in ids if i not in picks}
    labels = {}
    for idx in picks:
        comp, rank = info[idx]
        labels[ctx.name_of(idx)] = '%s %s·%s' % (comp, rank, ctx.name_of(idx))
    low = ['列兵', '上等兵', '一等兵']
    for i, idx in enumerate(ids):
        nm = ctx.name_of(idx)
        if nm in labels:
            continue
        comp = comps[i % len(comps)]
        labels[nm] = '%s %s·%s' % (comp, low[i % len(low)], nm)
    ctx.cfg['_name_labels'] = labels
    return picks

def _faction(ctx):
    mp = ctx.cfg.get('force_map') or ctx.cfg.get('_map') or ''
    pair = MAP_FACTION.get(mp, ('我軍', '敵軍'))
    fac = ctx.cfg.get('force_faction') or ctx.cfg.get('_faction')
    if not fac:
        fac = ctx.cfg.get('_bar_left') or ctx.cfg.get('_icon_faction')
    fe = ctx.cfg.get('force_enemy')
    if fac and fe:
        return (fac, fe)
    L = ctx.cfg.get('_bar_left'); R = ctx.cfg.get('_bar_right')
    if fac and L and R and fac in (L, R):
        enemy = R if fac == L else L
        mp2 = ctx.cfg.get('_map') or ''
        atk_fac = MAP_ATTACK.get(mp2)
        if atk_fac and time.time() - float(ctx.cfg.get('_side_ts') or 0) > 60:
            ctx.cfg['_side'] = 'atk' if fac == atk_fac else 'def'
            ctx.cfg['_side_ts'] = time.time()
        return (fac, enemy)
    if not fac:
        try:
            import os as _os
            fp = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'faction.txt')
            if _os.path.exists(fp):
                fac = open(fp, encoding='utf-8').read().strip() or None
        except Exception:
            fac = None
    if not fac:
        side = ctx.cfg.get('force_side') or ctx.cfg.get('_side')
        if side == 'atk':
            return (pair[0], pair[1])
        if side == 'def':
            return (pair[1], pair[0])
    if fac:
        if fac in pair:
            other = pair[1] if pair[0] == fac else pair[0]
        else:
            cand = MATCHUPS.get(fac, ['敵軍'])
            other = ctx.rnd.choice(cand) if cand else '敵軍'
        if other == fac:
            other = '敵軍'
        return (fac, other)
    side = ctx.cfg.get('_side')
    if side == 'atk':
        return (pair[0], pair[1])
    if side == 'def':
        return (pair[1], pair[0])
    return pair

def _read_map_file():
    try:
        import os as _os
        fp = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'map.txt')
        if _os.path.exists(fp):
            return open(fp, encoding='utf-8').read().strip() or None
    except Exception:
        return None

def _rate(ctx, key):
    try:
        v = float(ctx.cfg.get(key, 1.0))
    except Exception:
        v = 1.0
    return max(0.2, min(3.0, v))

def _init(ctx, now):
    _state.clear()
    ctx.cfg['_war'] = True
    _state.update({'map': (ctx.cfg.get('force_map') or ctx.cfg.get('_map') or _read_map_file() or '前線'), 'fac': ctx.cfg.get('_faction'), 'war': True, 't0': now, 'intro_done': 0,
                   'leader_t': now, 'order_t': now, 'soldier_t': now, 'wipe_t': now, 'squad_t': now,
                   'companies': {'第1連': 0, '第2連': 0, '第3連': 0, '第4連': 0, '第5連': 0},
                   'next_no': 6, 'started': True, 'leaders': _pick_leaders(ctx),
                   'thresholds': set(), 'beh_done': False, 'last_tickets': None,
                   'map_line_t': now, 'fac_line_t': now, 'map_rally_t': now, 'fac_hq_t': now, 'fac_scene_t': now})
    fac = _faction(ctx)
    mp = ctx.cfg.get('force_map') or _state['map'] or '戰場'
    try:
        import os as _os
        with open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'overlay.log'), 'a', encoding='utf-8') as fh:
            fh.write(time.strftime('[%H:%M:%S] ') + 'war_init: map=%r fac=%r side=%r\n' % (mp, fac, ctx.cfg.get('_side')))
    except Exception:
        pass
    if fac[0] in HQ_NAME:
        ctx.cfg['_hq_name'] = HQ_NAME[fac[0]]
    elif ctx.cfg.get('_hq_name'):
        pass  # 保留上次识别到的指挥部名
    else:
        ctx.cfg['_hq_name'] = '戰區指揮部'
    mode = ctx.cfg.get('_mode') or 'ops'
    nm = ctx.cfg.get('_new_match_ts')
    fresh_load = isinstance(nm, (int, float)) and now - nm < 120
    tk0 = ctx.cfg.get('_battalion_tickets')
    early = isinstance(tk0, int) and tk0 >= 120
    if (fresh_load or early) and mode == 'conquest' and not _state.get('conq_intro'):
        _state['conq_intro'] = True
        _command(ctx, '%s 戰區：爭奪據點，控制多數據點即可消耗敵軍兵力' % mp)
        _command(ctx, '參戰部隊：%s 對 %s' % fac)
        rp = list(RALLY.get(fac[0], []))
        if rp:
            _command(ctx, ctx.pick(rp))
    if (fresh_load or early) and mode == 'ops':
        if now - ctx.cfg.get('_hq_intro_ts', 0) > 60:
            ctx.cfg['_hq_intro_ts'] = now
            _command(ctx, '%s 戰區：本日作戰開始' % mp)
        side0 = ctx.cfg.get('_side')
        if side0 == 'def':
            _command(ctx, ctx.pick(DEF_INTRO.get(fac[0], ['依托陣地阻擊敵軍'])))
        else:
            _command(ctx, ctx.pick(LONG_INTRO).format(f=fac[0], obj=ctx.rnd.choice(OBJ)))
        _command(ctx, '參戰部隊：%s 對 %s' % fac)
        rp = list(RALLY.get(fac[0], [])) + list(MAP_RALLY.get(mp, []))
        if rp:
            _command(ctx, ctx.rnd.choice(rp))

def on_start(ctx):
    fac0 = ctx.cfg.get('force_faction') or ctx.cfg.get('_faction')
    if not fac0:
        try:
            import os as _os
            fp = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'faction.txt')
            if _os.path.exists(fp):
                fac0 = open(fp, encoding='utf-8').read().strip() or None
        except Exception:
            fac0 = None
    if fac0 in HQ_NAME:
        ctx.cfg['_hq_name'] = HQ_NAME[fac0]
    elif not ctx.cfg.get('_hq_name'):
        ctx.cfg['_hq_name'] = '戰區指揮部'

def on_tick(ctx):
    if not ctx.cfg.get('war_mode', True):
        return
    if not ctx.cfg.get('_in_match', True):
        return
    now = time.time()
    ctx.cfg['_war'] = True
    fac0 = _faction(ctx)[0]
    if fac0 in HQ_NAME:
        ctx.cfg['_hq_name'] = HQ_NAME[fac0]
    in_match = bool(ctx.cfg.get('_in_match', False))
    if not in_match:
        _state['last_out'] = now
        return
    mp = ctx.cfg.get('force_map') or ctx.cfg.get('_map')
    if not mp:
        try:
            import os as _os
            fp = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'map.txt')
            if _os.path.exists(fp):
                mp = open(fp, encoding='utf-8').read().strip() or None
        except Exception:
            mp = None
    mp = mp or '前線'
    fac_now = ctx.cfg.get('_faction')
    # 阵营变化只更新名称，不重开简报
    if _state.get('started') and fac_now and _state.get('fac') != fac_now:
        _state['fac'] = fac_now
        ctx.cfg['_hq_name'] = HQ_NAME.get(fac_now, '戰區指揮部')
    # 只有"从非对局进入对局"且间隔超过 30 秒才算新局
    new_session = (not _state.get('started'))
    nm = ctx.cfg.get('_new_match_ts')
    if isinstance(nm, (int, float)) and nm > _state.get('seen_new_match', 0):
        _state['seen_new_match'] = nm
        new_session = True
    if new_session:
        _init(ctx, now)
        _state['seen_new_match'] = ctx.cfg.get('_new_match_ts') or 0
        _state['last_out'] = now
        return
    # 小剧场队列
    q = _state.get('scene_q') or []
    if q:
        left = []
        for due, who_role, txt in q:
            if now >= due:
                ids_all = list(ctx.app.name_map.keys()) or [0]
                comps = ['第1連', '第2連', '第3連', '第4連', '第5連', '第6連']
                ranks = RANKS.get((ctx.cfg.get('_faction') or ''), ['上尉', '中尉', '軍士長'])
                if who_role == 'leader':
                    idx = ctx.rnd.choice(ids_all)
                    officers = OFFICER_RANKS.get((ctx.cfg.get('_faction') or ''), ['少尉', '中尉', '上尉'])
                    lab = '%s %s·%s' % (ctx.rnd.choice(comps), ctx.rnd.choice(officers), ctx.name_of(idx))
                    ctx.say(lab, txt if _side_ok(ctx, txt) else '收到', 'team')
                elif who_role == 'squad':
                    idx = ctx.rnd.choice(ids_all)
                    lab = '%s %s·班長·%s' % (ctx.rnd.choice(comps), ctx.rnd.choice(NCO_RANKS[:3]), ctx.name_of(idx))
                    ctx.say(lab, txt if _side_ok(ctx, txt) else '收到', 'team')
                elif who_role == 'soldier':
                    idx = ctx.rnd.choice(ids_all)
                    lab = '%s %s·%s' % (ctx.rnd.choice(comps), ctx.rnd.choice(ENLISTED_RANKS), ctx.name_of(idx))
                    ctx.say(lab, txt if _side_ok(ctx, txt) else '收到', 'team')
                else:
                    _command(ctx, txt)
            else:
                left.append((due, who_role, txt))
        _state['scene_q'] = left
    if _state.get('scene_q'):
        return
    if now - _state.get('charge_t', 0) > ctx.rnd.uniform(150, 240) and not _state.get('scene_q'):
        _state['charge_t'] = now
        side_c = ctx.cfg.get('force_side') or ctx.cfg.get('_side')
        _fac_c = _faction(ctx)
        enemy_c = SLUR.get(_fac_c[1], _fac_c[1])
        pool = CHARGE_FAC.get(_fac_c[0]) if side_c == 'atk' else CHARGE_SPEECH_DEF
        if not pool:
            pool = CHARGE_SPEECH_ATK if side_c == 'atk' else CHARGE_SPEECH_DEF
        lines = [x.replace('{e}', enemy_c) for x in ctx.rnd.choice(pool)]
        _state['scene_q'] = [(now + i * 1.3, 'hq', ln) for i, ln in enumerate(lines)]
        try:
            prefix = {'德軍': 'de', '英軍': 'en', '法軍': 'fr', '義軍': 'it', '俄軍': 'ru', '紅軍': 'su'}.get(_fac_c[0])
            import glob as _g, os as _o
            root_s = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))
            all_ref = [ _o.path.basename(x) for x in _g.glob(_o.path.join(root_s, 'sounds', 'mix_*.wav')) ]
            pref = [x for x in all_ref if prefix and x.startswith('mix_ref_%s' % prefix)]
            cands = pref or all_ref or ['whistle_long.wav']
            last = _state.get('last_sfx')
            cands = [c for c in cands if c != last] or cands
            pick_sfx = ctx.rnd.choice(cands)
            _state['last_sfx'] = pick_sfx
            ctx._play_sound(pick_sfx)
        except Exception:
            pass
        return
    if now - _state.get('fac_scene_t', 0) > ctx.rnd.uniform(150, 240) and not _state.get('scene_q'):
        _state['fac_scene_t'] = now
        fs = FACTION_SCENES.get(fac0)
        if fs:
            _state['scene_q'] = [(now + i * ctx.rnd.uniform(1.2, 2.2), role, txt) for i, (role, txt) in enumerate(ctx.rnd.choice(fs))]
            return
    if now - _state.get('scene_t', 0) > ctx.rnd.uniform(60, 120):
        _state['scene_t'] = now
        _map_sc = MAP_SCENES.get(mp or '')
        _m = ctx.cfg.get('_mode')
        _mode_sc = MODE_SCENES_CONQ if _m == 'conquest' else (MODE_SCENES_OPS if _m == 'ops' else [])
        _r = ctx.rnd.random()
        if _map_sc and _r < 0.45:
            sc = list(ctx.rnd.choice(_map_sc))
            _command_scene = True
        elif _mode_sc and _r < 0.65:
            sc = list(ctx.rnd.choice(_mode_sc))
        elif ctx.rnd.random() < 0.35:
            sc = list(ctx.rnd.choice(SQUAD_SCENES))
        elif ctx.rnd.random() < 0.45:
            sc = _gen_scene(ctx)
        else:
            all_sc = SCENES + GRIM_SCENES
            avail = [s for s in all_sc if s not in (_state.get('scene_recent') or [])] or all_sc
            chosen = ctx.rnd.choice(avail)
            rec = _state.setdefault('scene_recent', [])
            rec.append(chosen)
            if len(rec) > 8:
                del rec[0]
            base = list(chosen)
            if len(base) > 2 and ctx.rnd.random() < 0.5:
                k = ctx.rnd.randint(1, len(base))
                base = base[:k]
            sc = base
        t0 = now
        _state['scene_q'] = [(t0 + i * ctx.rnd.uniform(1.2, 2.2), role, txt) for i, (role, txt) in enumerate(sc)]
    fac = _faction(ctx)
    # 开场 2 分钟内继续简报（共 4 条左右）
    if now - _state['t0'] < 120 and _state['intro_done'] < 3 and ctx.rnd.random() < 0.08:
        _state['intro_done'] += 1
        side0 = ctx.cfg.get('_side')
        if side0 == 'def':
            _command(ctx, ctx.pick(DEF_INTRO.get(fac[0], ['依托陣地阻擊敵軍'])))
        else:
            _command(ctx, ctx.pick(LONG_INTRO).format(f=fac[0], obj=ctx.rnd.choice(OBJ)))
    # 兵力阈值 / 新营 / 巨兽
    mode = ctx.cfg.get('_mode') or 'ops'
    tk = ctx.cfg.get('_battalion_tickets')
    prev_tk = _state.get('last_tickets')
    if mode == 'ops' and isinstance(tk, int):
        if prev_tk is None:
            # 首次读到：把已经越过的阈值静默标记，避免一次性全触发
            _state['thresholds'] = {lvl for lvl in (120, 80, 40) if tk <= lvl}
        if isinstance(prev_tk, int) and tk > prev_tk + 50:
            # 新营开始：重置阈值，可能触发巨兽
            _state['thresholds'] = set()
            _state['beh_done'] = False
            _command(ctx, '我軍新一營已投入戰場，各部隊重新集結')
            beh = BEHEMOTH.get(ctx.cfg.get('_map') or '')
            if beh and not _state['beh_done'] and ctx.rnd.random() < 0.7:
                _state['beh_done'] = True
                side = ctx.cfg.get('_side')
                if side == 'atk':
                    _command(ctx, ctx.rnd.choice(BEH_FRIENDLY).format(b=beh))
                else:
                    _command(ctx, ctx.rnd.choice(BEH_ENEMY).format(b=beh))
                ids = list(ctx.app.name_map.keys()) or [0]
                for _ in range(2):
                    ctx.say(ctx.name_of(ctx.rnd.choice(ids)), ctx.pick(REACT), 'team')
        if prev_tk == tk:
            if not isinstance(ctx.cfg.get('_quiet_since'), (int, float)):
                ctx.cfg['_quiet_since'] = now
        else:
            ctx.cfg['_quiet_since'] = None
        _state['last_tickets'] = tk
        for lvl, pool in ((120, TICKETS_MINOR), (80, TICKETS_BAD), (40, TICKETS_CRIT)):
            if tk <= lvl and lvl not in _state['thresholds']:
                _state['thresholds'].add(lvl)
                _command(ctx, ctx.rnd.choice(pool))
    # 旗点变化 → 指挥部 + 连长播报
    fl = ctx.cfg.get('_flags')
    if isinstance(fl, list) and len(fl) >= 3:
        old = _state.get('flags')
        if isinstance(old, list) and old != fl and (now - _state.get('flag_t', 0) > 20):
            n = min(len(old), len(fl))
            for i in range(n):
                a, b = old[i], fl[i]
                if a != b:
                    L = '%d-%d' % (i + 1, ctx.rnd.randint(1, 9))
                    if b == 1:
                        _command(ctx, '我軍已奪取座標%s' % L)
                        if _state.get('leaders'):
                            ctx.say(ctx.name_of(ctx.rnd.choice(_state['leaders'])), '報告：座標%s已拿下' % L, 'all')
                    elif b == 2:
                        _command(ctx, '座標%s失守，立即反擊' % L)
                        if _state.get('leaders'):
                            ctx.say(ctx.name_of(ctx.rnd.choice(_state['leaders'])), '報告：座標%s失守，請求支援' % L, 'all')
        _state['flags'] = list(fl)
        _state['flag_t'] = now
    # 连长公屏报战况（45~80 秒）
    if now - _state.get('label_t', 0) > 10 or len(_state.get('leader_info') or {}) + len(_state.get('soldier_comp') or {}) < len(ctx.app.name_map) - 2:
        _state['label_t'] = now
        try:
            _pick_leaders(ctx)
        except Exception:
            pass
    if now - _state.get('dbg_t', 0) > 10:
        _state['dbg_t'] = now
        try:
            import os as _os
            with open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'overlay.log'), 'a', encoding='utf-8') as fh:
                fh.write(time.strftime('[%H:%M:%S] ') + 'war_tick: in=%s leaders=%d names=%d hq=%r leader_t=%.1f\n' % (
                    ctx.cfg.get('_in_match'), len(_state.get('leaders') or []), len(ctx.app.name_map), ctx.cfg.get('_hq_name'), now - _state.get('leader_t', 0)))
        except Exception:
            pass
    if now - _state['leader_t'] > ctx.rnd.uniform(14, 24) / _rate(ctx, 'freq_leader'):
        _state['leader_t'] = now
        if not _state.get('leaders') and len(ctx.app.name_map) >= 5:
            _state['leaders'] = _pick_leaders(ctx)
        if _state['leaders']:
            who = _leader_label(ctx, ctx.rnd.choice(_state['leaders']))
            flag = '%d-%d' % (ctx.rnd.randint(1,9), ctx.rnd.randint(1,9))
            if ctx.rnd.random() < 0.55:
                base = ctx.pick(NAT_LEADER + COARSE_LEADER + NAT_HQ + COARSE_HQ + custom_pool('war_leader') + custom_pool('war_hq')).format(flag=flag) if ctx.rnd.random() < 0.6 else ctx.pick(NAT_LEADER + COARSE_LEADER).format(flag=flag)
            else:
                a = ctx.pick(L_ACT); bb = ctx.pick(L_TAIL)
                base = ctx.pick(L_TPL).format(a=a, b=bb, flag=flag)
            side = ctx.cfg.get('_side')
            if ctx.rnd.random() < 0.35:
                rp = list(LONG_RALLY_EXTRA) + list(RALLY.get(fac[0], [])) + list(MAP_RALLY.get(mp, []))
                if rp:
                    ctx.say(who, '同志們，' + ctx.rnd.choice(rp), 'all')
                    base = None
            if base is None and ctx.rnd.random() < 0.4:
                base = ctx.pick(LEADER_EXTRA)
            if base is None:
                side = ctx.cfg.get('_side')
                if side == 'atk':
                    base = ctx.rnd.choice(['報告：我連正沿預定路線推進，請求火力壓制座標%s' % flag,
                                           '報告：已突破第一道防線，正向座標%s突進' % flag,
                                           '報告：遭遇機槍火力，請求炮火支援後繼續推進'])
                else:
                    base = ctx.rnd.choice(['報告：我連堅守座標%s，敵軍攻勢被擊退' % flag,
                                           '報告：座標%s傷亡增加，請求補充' % flag,
                                           '報告：陣地穩固，等待命令'])
            ctx.say(who, base.replace('{flag}', flag), 'all')
    # 指挥部实时命令（60~100 秒，按战况）
    if now - _state['order_t'] > ctx.rnd.uniform(25, 40) / _rate(ctx, 'freq_hq'):
        _state['order_t'] = now
        flags = ctx.cfg.get('_flags') or []
        mode = ctx.cfg.get('_mode') or 'ops'
        tk = ctx.cfg.get('_battalion_tickets')
        mine = flags.count(1); theirs = flags.count(2)
        flag = '%d-%d' % (ctx.rnd.randint(1,9), ctx.rnd.randint(1,9))
        side = ctx.cfg.get('_side')
        if isinstance(tk, int) and tk <= 40:
            _command(ctx, ctx.rnd.choice(ORDERS_LONG))
        elif ctx.rnd.random() < 0.2:
            rp = list(LONG_RALLY.get(fac[0], [])) + list(LONG_RALLY_EXTRA) + list(RALLY.get(fac[0], []))
            if rp:
                _command(ctx, ctx.pick(rp))
            else:
                _command(ctx, ctx.pick(HQ_EXTRA_ORDERS).format(flag=flag))
        elif ctx.rnd.random() < 0.40:
            _command(ctx, ctx.pick(ORATORY_ATK if (ctx.cfg.get('force_side') or ctx.cfg.get('_side')) == 'atk' else ORATORY).format(f=fac[0]))
        elif ctx.rnd.random() < 0.5:
            _command(ctx, ctx.pick(H_TPL).format(flag=flag, unit=ctx.pick(H_UNIT), unit2=ctx.pick(H_UNIT)))
        elif ctx.rnd.random() < 0.4:
            _command(ctx, ctx.pick(HQ_EXTRA_ORDERS).format(flag=flag))
        elif side == 'def':
            _command(ctx, '指揮部：依託座標%s工事堅守，敵軍靠近再開火，節約彈藥！' % flag)
        elif side == 'atk':
            rp = list(RALLY.get(fac[0], [])) + list(MAP_RALLY.get(mp, []))
            s = ctx.rnd.choice(rp) if rp else '前進！'
            _command(ctx, '%s 進攻部隊繼續推進，壓上%s！不得停留！' % (s, flag))
        elif theirs > mine:
            _command(ctx, ctx.rnd.choice(ORDERS_LONG).format(company=comp, flag=flag))
        else:
            _command(ctx, '指揮部：鞏固陣地，保持壓力，勿給敵軍喘息。')
    # 站点情况总结
    if now - _state.get('situ_t', 0) > 90:
        _state['situ_t'] = now
        fl = ctx.cfg.get('_flags') or []
        if len(fl) >= 3:
            mine = [str(i+1) for i,v in enumerate(fl[:6]) if v == 1 ]
            foe = [str(i+1) for i,v in enumerate(fl[:6]) if v == 2 ]
            if mine or foe:
                msg = '戰況：我方控制據點%s，敵軍控制據點%s' % ('/'.join(mine) or '無', '/'.join(foe) or '無')
                _command(ctx, msg)
    # 指挥部补充播报
    if now - _state.get('extra_t', 0) > 30 / _rate(ctx, 'freq_hq'):
        _state['extra_t'] = now
        _command(ctx, pick_side(ctx, EXTRA_HQ + FACTION_HQ_EXTRA.get(fac[0], [])))
    # 士兵想家
    if now - _state['soldier_t'] > ctx.rnd.uniform(10, 18) / _rate(ctx, 'freq_soldier'):
        _state['soldier_t'] = now
        ids = list(ctx.app.name_map.keys()) or [0]
        ctx.say(_soldier_label(ctx, ctx.rnd.choice(ids)), pick_side(ctx, SOLDIER_LINES + EXTRA_SOLDIER + custom_pool('war_soldier') + COARSE_SOLDIER + SOLDIER_GENERIC + FACTION_SOLDIER.get(fac[0], []) + GRIM_SOLDIER + RAW_SOLDIER + RAW_SOLDIER + MAP_TERRAIN.get(mp or '', []) + _mode_lines(ctx)), 'team')
    # 地图专属台词（保证触发，不靠大池子随机）
    if now - _state.get('map_line_t', 0) > ctx.rnd.uniform(35, 60) / _rate(ctx, 'freq_soldier'):
        _state['map_line_t'] = now
        mp_lines = MAP_TERRAIN.get(mp or '') or []
        if mp_lines:
            ids = list(ctx.app.name_map.keys()) or [0]
            ctx.say(_soldier_label(ctx, ctx.rnd.choice(ids)), ctx.rnd.choice(mp_lines), 'team')
    # 国家/阵营专属台词
    if now - _state.get('fac_line_t', 0) > ctx.rnd.uniform(30, 55) / _rate(ctx, 'freq_soldier'):
        _state['fac_line_t'] = now
        flines = FACTION_SOLDIER.get(fac0) or []
        if flines:
            ids = list(ctx.app.name_map.keys()) or [0]
            ctx.say(_soldier_label(ctx, ctx.rnd.choice(ids)), pick_side(ctx, flines), 'team')
    # 地图/国家专属指挥部口号
    if now - _state.get('map_rally_t', 0) > ctx.rnd.uniform(70, 120) / _rate(ctx, 'freq_hq'):
        _state['map_rally_t'] = now
        rp = list(MAP_RALLY.get(mp or '', [])) or list(RALLY.get(fac0, []))
        if rp:
            _command(ctx, ctx.rnd.choice(rp))
    if now - _state.get('fac_hq_t', 0) > ctx.rnd.uniform(50, 90) / _rate(ctx, 'freq_hq'):
        _state['fac_hq_t'] = now
        hp = FACTION_HQ_EXTRA.get(fac0) or []
        if hp:
            _command(ctx, pick_side(ctx, hp))
    # 班长/队长发言
    if now - _state.get('squad_t', 0) > ctx.rnd.uniform(20, 40) / _rate(ctx, 'freq_leader'):
        _state['squad_t'] = now
        ids = [i for i in (list(ctx.app.name_map.keys()) or [0]) if i not in (_state.get('leader_info') or {})]
        if ids:
            idx = ctx.rnd.choice(ids)
            pool = custom_pool('war_squad') or SQUAD_LINES
            ctx.say(_squad_label(ctx, idx), pick_side(ctx, pool), 'team')
    # 连队全灭计数（模拟）：每 2~4 分钟一个连被打残
    if now - _state['wipe_t'] > ctx.rnd.uniform(10, 18) / _rate(ctx, 'freq_soldier'):
        _state['wipe_t'] = now
        comp = ctx.rnd.choice(list(_state['companies'].keys()))
        _state['companies'][comp] += 1
        n = _state['companies'][comp]
        if n >= 5:
            new_no = _state['next_no']; _state['next_no'] += 1
            new_name = '第%d連' % new_no
            _command(ctx, '指揮部通報：%s全滅' % comp)
            _command(ctx, '%s已改編為%s，已加入戰場' % (comp, new_name))
            _state['companies'].pop(comp, None)
            _state['companies'][new_name] = 0

RALLY = {
 '德軍': ['為了德意志！','為了皇帝！','衝破敵陣，德意志必勝！','德意志的兒郎們，前進！'],
 '英軍': ['為了國王！','天佑英王，前進！','為了帝國，衝上去！','大英帝國的子弟們，站穩！'],
 '法軍': ['為了法蘭西！','牢記凡爾登！','絕不後退！','法蘭西萬歲！'],
 '美軍': ['為了自由！','我們為自由而戰！','自由不會自己到來，衝！'],
 '鄂圖曼': ['為了蘇丹與祖國！','守住海峽！','真主見證，我們不退！'],
 '義軍': ['為了意大利！','阿爾卑斯之子，前進！','意大利萬歲！'],
 '奧匈': ['為了帝國與皇帝！','守住哈布斯堡的疆土！','前進，為了維也納！'],
 '俄軍': ['為了沙皇與俄羅斯！','同志們，前進！','俄羅斯母親在看著我們！'],
 '紅軍': ['為了革命！','工人階級萬歲！','打倒剝削者，前進！'],
 '白軍': ['為了俄羅斯！','保衛祖國！','志願軍的榮耀！'],
}
MAP_RALLY = {
 '凡爾登高地': ['牢記凡爾登，絕不後退！','他們休想通過！'],
 '索姆河': ['越過無人區！','衝出戰壕！'],
 '阿爾貢森林': ['守住這片森林！','林子裡是我們的戰場！'],
 '西奈沙漠': ['越過沙漠，衝向敵陣！'],
 '卡波雷托': ['守住山谷，寸土不讓！'],
 '亞眠': ['奪回街道，衝過去！'],
 '帕斯尚爾': ['踩過泥濘，前進！'],
 '察里津': ['守住察里津！','伏爾加河在我們身後！'],
}

LONG_RALLY = {
 '德軍': ['德意志的士兵們，我們的砲火已經把他們的壕溝翻了一遍，現在輪到你們了。',
         '拿出你們在坦能堡的勇氣，把他們從陣地裡趕出去，為了德意志。'],
 '英軍': ['大英帝國的子弟們，海軍在看著我們，國王在看著我們，別讓德國人越過這片泥地。',
         '我們不是第一批倒在這裡的人，也不會是最後一批，但今天這條線不能退。'],
 '法軍': ['法蘭西的兒子們，凡爾登就在身後，我們每退一步，家就離敵人近一步。',
         '記住馬恩河，記住凡爾登，今天我們一步也不後退。'],
 '美軍': ['我們跨過大西洋來到這裡，不是為了在泥裡挖個坑然後回家。',
         '自由不是免費的，今天讓德國人知道我們來真的。'],
 '鄂圖曼': ['蘇丹的子民，海峽在我們身後，家園在我們腳下，敵人想過去就先問問我們的刺刀。',
           '真主見證，我們守的是自己的土地，一步也不能讓。'],
 '義軍': ['阿爾卑斯的子弟們，山在我們身後，退一步就是家鄉。',
         '薩伏依的榮耀就在今天，爬上去，把他們攆下山。'],
 '奧匈': ['帝國很大，但每一寸都要我們自己去守。',
         '各民族都聽著：皇帝的命令只有一個，守住這條線。'],
 '俄軍': ['俄羅斯母親的兒子們，我們人多，我們的意志比他們更硬。',
         '不要怕砲彈，往前衝，敵人比我們更怕。'],
 '紅軍': ['同志們，工人和農民第一次有了自己的國家，今天誰也不能把它奪走。',
         '為了蘇維埃，為了明天，前進。'],
 '白軍': ['我們為俄羅斯而戰，不是為某個人，是為了我們心中的祖國。',
         '志願軍的弟兄們，守住陣地，援軍就在路上。'],
}

BEHEMOTH = {
 '亞眠': '裝甲列車', '阿爾貢森林': '裝甲列車', '西奈沙漠': '裝甲列車', '蘇伊士': '裝甲列車',
 '聖康坦疤痕': '裝甲列車', '蘇瓦松': '夏爾2C', '帕斯尚爾': '裝甲列車',
 '蒙特格拉帕': '齊柏林飛艇', '舞廳突襲': '齊柏林飛艇', '阿爾比恩': '無畏艦',
 '赫爾戈蘭灣': '無畏艦', '加利西亞': '齊柏林飛艇',
}
BEH_FRIENDLY = ['我方巨獸已投入戰場，{b}！全軍跟進！', '巨獸出動：{b}，趁機推進！']
BEH_ENEMY = ['敵軍巨獸出現：{b}！注意規避！', '敵方{b}已進入戰區，各單位小心！']
REACT = ['巨獸來了，快躲！', '打巨獸！', '別站在空地上！', '分散開！', '集火巨獸！']
TICKETS_MINOR = ['傷亡開始擴大，注意掩護。', '各部隊謹慎推進，減少暴露。']
TICKETS_BAD = ['傷亡過半，各連轉入防禦！', '形勢嚴峻，堅守現有陣地！']
TICKETS_CRIT = ['傷亡慘重，預備隊全數投入！', '最後一搏，全軍上刺刀！']

EXTRA_HQ = [
 '各部隊注意節約彈藥，補給由後方統一調度。',
 '傷員優先後送，輕傷者繼續堅守。',
 '通訊兵保持線路暢通，發現敵情立即回報。',
 '炮兵注意觀測，隨時準備延伸射擊。',
 '各連保持聯繫，勿各自為戰。',
 '敵軍可能發起反撲，各單位提高警覺。',
]
EXTRA_SOLDIER = [
]
LEADER_EXTRA = [
 '報告：我連傷亡三分之一，請求補充', '報告：彈藥告急，請求補給',
 '報告：已佔領指定區域，正在構築工事', '報告：敵軍反撲，請求火力支援',
 '報告：與右翼失去聯絡', '報告：發現敵軍坦克，請求反坦克武器',
 '報告：俘獲敵軍士兵一名', '報告：我連已按時到達指定位置',
 '報告：請求醫療隊前移', '報告：敵軍施放毒氣，我連戴上防毒面具',
]
HQ_EXTRA_ORDERS = [
 '指揮部：各部隊報告位置與傷亡，十分鐘內上報',
 '指揮部：注意節約砲彈，優先打擊敵軍集結',
 '指揮部：敵軍可能在夜間發動突襲，加強警戒',
 '指揮部：工兵部隊優先修復被毀道路',
 '指揮部：醫療隊前移至二線，方便收治傷員',
 '指揮部：預備隊向{flag}方向靠近，待命',
 '指揮部：壓制敵軍砲兵，掩護我方步兵推進',
 '指揮部：侦察加大对{flag}方向的侦察',
]

L_ACT = ['我連傷亡增加','彈藥快用完了','陣地遭到砲擊','發現敵軍正在集結','與敵軍遭遇','俘虜一名敵兵',
         '傷員較多','機槍火力被壓制','通訊中斷','左翼出現敵軍','右翼被包抄','戰壕被炸塌',
         '敵軍坦克接近','敵機低空掃射','毒氣警報','反衝擊失敗','已推進兩百米','正在構築工事']
L_TAIL = ['請求指示','請求火力支援','請求補給','請求醫療隊','等待命令','請示下一步','需要增援','請求炮火壓制']
L_TPL = ['報告：{a}，{b}', '報告：{a}，座標{flag}，{b}', '報告：座標{flag}，{a}，{b}']
H_TPL = [
 '指揮部：{unit}向座標{flag}推進，{unit2}掩護',
 '指揮部：壓制座標{flag}敵軍火力，{unit}準備突擊',
 '指揮部：{unit}在座標{flag}構築工事，防止敵軍反撲',
 '指揮部：敵軍在座標{flag}集結，{unit}前往阻擊',
 '指揮部：{unit}傷亡過大，撤至座標{flag}休整',
 '指揮部：砲兵準備覆蓋座標{flag}，{unit}待炮火延伸後前進',
 '指揮部：{unit}堅守座標{flag}，不得後退',
 '指揮部：預備隊向座標{flag}靠攏，聽候命令',
]
H_UNIT = ['第1連','第2連','第3連','第4連','第5連','突擊隊','機槍組','工兵分隊','預備隊']

LONG_RALLY_EXTRA = [
 '弟兄們，看看身邊的戰友！我們身後就是家鄉，退一步就是他們的災難，前進！',
 '敵人也是人，也會害怕！用我們的勇氣壓垮他們，把他們趕出這片土地！',
 '今天流的血，會換來明天的和平，讓敵人記住我們的名字！',
 '不要怕砲火！砲火越猛，說明敵人越怕我們，衝上去！',
 '我們的旗幟不能倒下！人在旗在，前進！',
 '這一仗不僅為自己，也為倒下的弟兄，為他們報仇！',
]

NAT_LEADER = [
 '長官，這邊頂不住了，對面人太多，座標{flag}',
 '彈藥快見底了，能不能送點上來',
 '我們連傷亡不小，得補點人',
 '對面在集結，看樣子要衝我們這段',
 '剛打退他們一次，估計還會再來',
 '機槍卡殼了，正在修，先頂一下',
 '傷員太多，擔架不夠用',
 '我這邊安全，可以抽人去支援',
 '他們在挖工事，八成想守',
 '發現對面軍官，要不要打掉',
 '通訊斷了，剛恢復',
 '能給點炮火支援嗎，座標{flag}',
 '弟兄們有點撐不住，說點什麼吧',
 '對面好像換防了，動靜不對',
 '我們已經到位，等你命令',
 '這段戰壕塌了，正在搶修',
]
NAT_HQ = [
 '各連注意，別紮堆，散開前進',
 '炮火一停就往上衝，別磨蹭',
 '彈藥省著點用，補給不一定跟得上',
 '傷員先往後送，別拖',
 '對面要反撲了，做好準備',
 '左邊那段交給你們了，頂住',
 '砲兵再壓一輪，結果步兵上',
 '別戀戰，拿下就鞏固',
 '通訊保持暢通，別都悶著',
 '注意側翼，別被抄了後路',
 '預備隊準備好，聽我命令',
 '天黑之前必須拿下這一段',
 '打得漂亮，繼續保持',
 '別追太深，小心埋伏',
 '把俘虜帶回來問問情況',
]

COARSE_LEADER = [
 '他媽的，對面人多得跟螞蟻一樣',
 '彈藥見底了，給老子送點上來',
 '這段快頂不住了，趕緊派人',
 '對面在集結，狗日的又要衝了',
 '剛幹掉幾個，我們也躺了兩個',
 '機槍又卡了，這破槍',
 '傷員叫得心煩，快點送下去',
 '對面砲兵打得太準了，換個位置',
 '我們被壓得抬不起頭',
 '側翼空著，被人摸過來就完了',
 '弟兄們快撐不住了，說點鼓勁的',
 '對面在喊話，別理那幫孫子',
 '他們想包我們，得撤',
 '這段戰壕跟泥坑一樣',
 '手都凍僵了，扳機都扣不動',
 '對面好像換防，動靜不對',
 '我這邊還能頂，別管我',
 '要打就快打，磨蹭什麼',
 '對面機槍點在那邊，給它來一炮',
 '彈藥車呢？怎麼還沒到',
 '我們連剩不到一半人了',
 '剛才那發差點頭上開花',
]
COARSE_HQ = [
 '都給我頂住，誰退誰負責',
 '別他媽紮堆，散開',
 '炮火一停就上，別磨蹭',
 '彈藥省著，補給不一定到得了',
 '誰再亂開槍我斃了他',
 '傷員先撤，別拖累弟兄',
 '左邊那段頂不住就叫我',
 '對面要來了，都精神點',
 '拿下這塊就鞏固，別貪',
 '別追了，小心埋伏',
 '通訊兵呢？怎麼又斷了',
 '預備隊準備，聽我口令',
 '天黑前必須拿下，不然都別睡',
 '打得可以，繼續壓',
 '抓個舌頭回來問問',
 '誰看見對面指揮官了',
 '別慌，按訓練的來',
 '砲兵呢？給我壓住對面機槍',
 '這仗打完請你們喝酒',
 '頂不住也得頂，後面是家',
]
COARSE_SOLDIER = [
 '他媽的',
 '娘的',
 '操',
 '靠',
 '幹',
 '這鬼地方',
 '我他媽',
 '誰他媽',
 '他娘的',
 '這他媽',
 '操他媽的砲兵',
 '媽的又來',
 '別他媽擠',
 '滾',
 '讓開',
 '閉嘴',
 '別吵',
 '吵什麼',
 '吵死了',
 '這破槍',
 '卡殼了',
 '媽的卡殼',
 '彈匣呢',
 '誰拿我彈匣',
 '老子',
 '老子不幹了',
 '誰敢',
 '來啊',
 '誰怕誰',
 '我他媽受不了',
 '他娘的這仗',
 '操 又趴下',
 '娘的 起來',
 '別拉我',
 '鬆手',
 '疼',
 '媽的疼',
 '這他媽也能打中',
 '我他媽眼睛花了',
]

COARSE_LEADER += [
 '不要怕機槍，衝近了他們就打不準了！',
 '跟著我，別抬頭，一口氣衝過去',
 '等砲火一停就上，別猶豫',
 '散開點，別擠在一起當靶子',
 '對面火力太猛，抬不起頭',
 '給我兩挺機槍，我能頂住',
 '這段守不住就退到後面那條',
 '對面坦克上來了，反坦克武器呢',
 '我們被包了半邊，快來人',
 '傷員太多，先撤重傷的',
 '對面好像沒彈藥了，趁現在',
 '誰在後面放冷槍',
 '這破地方連個掩體都沒有',
 '弟兄們，跟我上，別當孬種',
]
COARSE_HQ += [
 '誰再擅自撤退，軍法從事',
 '都聽好了，給我頂到天黑',
 '砲兵掩護，步兵準備衝',
 '把俘虜帶回來，我要問話',
 '對面快撐不住了，加把勁',
 '別省砲彈了，給我砸',
 '這一段丟了，提頭來見',
 '預備隊上，把缺口堵住',
 '傷員往後送，別在這裡哼哼',
 '打完這仗，活著的都有賞',
]

SCENES = [
 [('soldier', '長官'), ('leader', '講'), ('soldier', '左邊有人'), ('leader', '幾個'), ('soldier', '看不清'), ('leader', '那就別動')],
 [('leader', '彈藥'), ('soldier', '沒了'), ('leader', '一人幾發'), ('soldier', '三發'), ('leader', '省著 別亂打')],
 [('soldier', '我們被圍了'), ('leader', '誰說的'), ('soldier', '後面也沒人了'), ('leader', '那就往後打')],
 [('hq', '位置'), ('leader', '不知道'), ('hq', '看地圖'), ('leader', '地圖濕了'), ('hq', '……描述一下')],
 [('soldier', '我中彈了'), ('leader', '哪'), ('soldier', '不知道 疼'), ('leader', '按住 別動')],
 [('soldier', '對面喊話'), ('leader', '喊什麼'), ('soldier', '聽不清 好像在笑'), ('leader', '別理 打好你的')],
 [('soldier', '我渴'), ('leader', '忍'), ('soldier', '忍多久'), ('leader', '忍到死或者忍到補給')],
 [('leader', '誰還有煙'), ('soldier', '我'), ('leader', '給我一根'), ('soldier', '最後一根'), ('leader', '……那你自己抽')],
 [('soldier', '班長呢'), ('soldier', '剛才還在'), ('soldier', '現在呢'), ('soldier', '……'), ('soldier', '算了')],
 [('leader', '換班'), ('soldier', '幾點'), ('leader', '不知道 天黑就換'), ('soldier', '天還亮著'), ('leader', '那就等著')],
 [('soldier', '對面在挖'), ('leader', '挖就挖'), ('soldier', '他們挖到我們這邊了'), ('leader', '那就扔雷')],
 [('leader', '你叫什麼'), ('soldier', '新來的'), ('leader', '我問名字'), ('soldier', '……忘了')],
 [('soldier', '長官 我們能贏嗎'), ('leader', '不知道'), ('soldier', '那打什麼'), ('leader', '打著打著就知道了')],
 [('soldier', '我鞋丟了'), ('leader', '找'), ('soldier', '找不到'), ('leader', '那就光腳 走')],
 [('soldier', '這個人還能救嗎'), ('leader', '不能'), ('soldier', '那怎麼辦'), ('leader', '放著 打完再收')],
 [('hq', '傷亡'), ('leader', '一半'), ('hq', '還能打嗎'), ('leader', '能'), ('hq', '好')],
 [('soldier', '我聽見腳步聲'), ('leader', '自己人'), ('soldier', '不對'), ('leader', '那就開槍')],
 [('soldier', '砲擊停了'), ('leader', '停了就是他們要上了'), ('soldier', '那我們'), ('leader', '準備')],
 [('soldier', '水壺空了'), ('soldier', '我的也空了'), ('leader', '去後面找'), ('soldier', '後面也空了')],
 [('leader', '你看那邊'), ('soldier', '什麼'), ('leader', '旗'), ('soldier', '我們的嗎'), ('leader', '不知道 打完再看')],
 [('soldier', '長官 我害怕'), ('leader', '怕就對了'), ('soldier', '那你怕嗎'), ('leader', '怕 但沒用')],
 [('soldier', '我的槍卡了'), ('leader', '拉栓'), ('soldier', '拉不動'), ('leader', '用腳踹'), ('soldier', '踹不動'), ('leader', '扔了 撿對面的')],
 [('hq', '預備隊'), ('leader', '沒有'), ('hq', '一個都沒有'), ('leader', '都在這了'), ('hq', '……撐住')],
 [('soldier', '對面坦克'), ('leader', '找掩體'), ('soldier', '沒有掩體'), ('leader', '挖一個')],
 [('soldier', '我想寫信'), ('leader', '寫'), ('soldier', '不知道寫給誰'), ('leader', '寫給自己')],
 [('leader', '誰在後面跑'), ('soldier', '不是我'), ('leader', '站住！'), ('soldier', '不是我'), ('leader', '回來')],
 [('soldier', '煙 有煙'), ('leader', '不是我們的'), ('soldier', '誰的'), ('leader', '毒氣'), ('soldier', '跑！')],
 [('soldier', '我們還剩幾個人'), ('leader', '數一下'), ('soldier', '一二三'), ('soldier', '三'), ('leader', '那就三個')],
 [('hq', '報告情況'), ('leader', '很糟'), ('hq', '多糟'), ('leader', '糟到不想說'), ('hq', '……知道了')],
 [('soldier', '班長 你流血了'), ('leader', '知道'), ('soldier', '包一下'), ('leader', '打完再說')],
]

ORATORY = [
 '{f}的兒女們！腳下這片土地埋著我們的先人，退一步就是亡國滅種，給我頂住！',
 '敵人以為砲火能炸垮我們的意志，他們錯了！{f}的子孫從不屈服！',
 '今天，我們不是在為自己而戰，是為身後的城市、為家中的親人而戰！',
 '讓敵人記住這一天！記住{f}的軍隊是如何把他們擋在陣地之前的！',
 '我不管你們有多累、多怕，陣地在人在，陣地亡人亡！',
 '士兵們！你們的每一發子彈都在書寫{f}的歷史，別讓後人恥笑我們！',
 '敵軍的攻勢已經到了強弩之末，再頂住這一波，勝利就是我們的！',
 '看看你們身邊的弟兄！為他們而戰，為倒下的弟兄報仇！',
 '沒有人會來救我們，能救我們的只有手裡的槍和身邊的戰友！',
 '我就在這裡，和你們一起，直到最後一刻！',
 '{f}的旗幟絕不能倒下，人在旗在！',
 '這一仗打完，活著的人可以驕傲地說：我守住了！',
 '別怕死，怕死的人死得最快！拿起武器，跟我上！',
 '敵人也是血肉之軀，他們也會怕，衝上去他們就會退！',
 '為了{f}，為了榮耀，前進！',
 '我們的砲兵已經壓制住敵人，現在是反擊的時候！',
 '牢記我們的口號：不許後退一步！',
 '讓敵人的鮮血染紅這片土地，作為對陣亡弟兄的祭奠！',
 '全軍聽令：死守陣地，直到最後一人！',
 '歷史會記住今天，記住我們每一個人的名字！',
]


ORATORY_ATK = [
 '{f}的勇士們！敵人就在那道防線後面，衝過去，把他們從陣地裡趕出去！',
 '今天我們不是來守的，是來奪的！拿下據點，勝利就是我們的！',
 '敵人的防線不過是土牆和鐵絲網，擋不住我們的決心！',
 '抱著必勝的信念衝鋒！讓敵人知道誰才是這片土地的主人！',
 '傷亡再大也要往前推，退一步就前功盡棄！',
 '{f}的軍隊從不退縮，今天也一樣，前進！',
 '打穿他們的防線，讓他們知道面對的是什麼樣的軍隊！',
 '弟兄們，第一個衝上陣地的人，我親自為他請功！',
 '砲火掩護結束就往上衝，不要給敵人喘息的機會！',
 '我們已經付出這麼多代價，絕不能停在最後一步！',
 '衝上去！讓敵人看看{f}士兵的勇氣！',
 '我軍砲兵將持續壓制敵軍縱深，各部隊大膽穿插！',
 '各營連按突擊梯隊展開，砲火準備完成後同時發起衝擊！',
 '{f}的榮耀在此一戰，全軍突擊！',
 '最後一波了，拿出你們全部的力氣，跟我上！',
]

ORATORY += [
 '{f}的士兵們！我們身後就是家園，敵人的每一步都要用血來換！',
 '守住陣地！讓敵人知道，這片土地不是他們能踏進來的地方！',
 '砲火再猛也不要怕，躲進掩體，等他們上來再打！',
 '敵人的攻勢總會衰竭，只要我們撐住，勝利就是我們的！',
 '每一寸戰壕都要用命去守，退一步就是萬丈深淵！',
 '弟兄們，看看你們的槍，看看身邊的人，我們無路可退！',
 '讓敵人的屍體鋪滿陣地前面，作為他們侵略的代價！',
 '死守！直到最後一顆子彈，最後一個人！',
]
GEN_SOLDIER = [
 '長官，對面好像又要衝了', '我們這邊人越來越少', '彈藥快沒了', '對面的砲打得太準',
 '我好像看到他們在移動', '這邊需要支援', '有個弟兄受傷了', '戰壕快塌了',
 '他們在喊話', '對面的機槍一直沒停', '我這邊視線被煙挡住了', '手榴彈用完了',
 '我們被壓制住了', '對面有偵察', '通訊兵那邊怎麼樣了', '這段只剩我們幾個',
 '他們好像繞到後面去了', '要不要撤到下一道戰壕', '我們的砲兵呢', '什麼時候換防',
]
GEN_LEADER = [
 '頂住，別慌', '再撐一會兒', '我這就調人過去', '省著點打', '別露頭',
 '知道了，注意隱蔽', '堅持住，援軍快到了', '把傷員先送下去', '機槍掩護，其他人轉移',
 '別亂開槍，等他們近了再打', '我去看看', '按我說的做', '很好，繼續保持',
 '不要戀戰，保存實力', '收到，我來處理', '這種事別再發生', '乾得好',
]
def _gen_scene(ctx):
    n = ctx.rnd.randint(1, 5)
    out = []
    for i in range(n):
        if ctx.rnd.random() < 0.65:
            out.append(('soldier', ctx.pick(GEN_SOLDIER)))
        else:
            out.append(('leader', ctx.pick(GEN_LEADER)))
    return out


# ===== 扩充台词（战场模式）=====
NAT_LEADER += ['给我三分钟，我把人整一下', '别管我，先看住左边', '子弹省着点，别扫射',
               '对面一动就报我', '这一波顶过去就好办了', '我这边还差点人',
               '你们稳住，我去看看', '别慌，按刚才说的来', '谁还有手榴弹']
COARSE_LEADER += ['他妈的又冲上来了', '谁把机枪丢那儿的', '都趴下，别抬头', '跟我走，别掉队',
                  '这破仗什么时候是个头', '顶不住就退，别硬送', '你们几个跟紧我']
NAT_HQ += ['各级指挥员，向我报告位置', '各连注意间隔，别挤在一处', '按计划行动，不要擅自改变方向',
           '伤员优先，别的都可以等', '我要的是结果，不是借口']
ORATORY += ['士兵们，你们的家人正在看着你们，别让他们失望！', '今天流的每一滴血，都会记在史册上！',
            '敌人不可怕，可怕的是我们自己的恐惧，克服它！', '为阵亡的弟兄，为活着的家人，战斗到底！']

SLUR = {'德軍': '德國佬', '英軍': '英國佬', '法軍': '法國佬', '美軍': '美國佬',
        '鄂圖曼': '土耳其佬', '義軍': '意大利佬', '奧匈': '奧匈佬', '俄軍': '俄國佬',
        '紅軍': '赤匪', '白軍': '白匪', '塞軍': '塞爾維亞佬'}
CHARGE_SPEECH_ATK = [
 ['我們已經拉開了地獄的帷幕！', '現在，讓這群{e}看看——', '誰！才是真正的魔鬼！', '殺！直到大地浸透他們的鮮血！'],
 ['不要在壕溝裡等死，衝出去！', '用刺刀告訴這群{e}：', '這片陣地，是我們的！', '前進！直到最後一個人！'],
 ['炮兵已經把他們的防線撕開了口子！', '現在輪到我們了——', '衝進去的，是英雄；退下來的，是懦夫！', '殺！不許回頭！'],
 ['這是我們最後一次衝鋒。', '要嘛踩著{e}的屍體過去，', '要嘛死在衝鋒的路上。', '沒有第三條路！'],
]
CHARGE_SPEECH_DEF = [
 ['他們以為幾輪炮火就能打垮我們。', '讓他們看看——', '什麼叫死守到底！', '人在陣地在！'],
 ['把{e}放到近距離再打！', '節約彈藥，瞄準了再開槍。', '這道壕溝，就是他們的墳墓！', '一步也不許退！'],
]

CHARGE_FAC = {
 '德軍': [
  ['我們已經拉開了地獄的帷幕！', '現在，讓這群{e}看看——', '誰！才是真正的魔鬼！', '殺！直到大地浸透他們的鮮血！'],
  ['不要在壕溝裡等死，衝出去！', '用刺刀告訴這群{e}：', '這片陣地，是我們的！', '前進！直到最後一個人！'],
 ],
 '英軍': [
  ['他們的人數比我們多，', '但他們沒有英國人的勇敢！', '衝上去，結束這場戰爭！', '為了國王，為了大英帝國！'],
  ['在衝進巴格達之前，我們絕不停手！', '為了國王陛下與祖國，', '為了榮耀與大英帝國——', '前進！'],
  ['讓他們看著海峽燃起大火！', '把這群{e}徹底擊潰！', '英軍的旗幟，絕不落下！'],
 ],
 '法軍': [
  ['{e}在我們的家園盤踞太久了！', '把這群混蛋趕出法蘭西！', '為了法蘭西，為了子孫——', '衝鋒！'],
  ['進攻就是最好的防守！', '不要在戰壕裡等死，', '把他們從陣地上趕出去！', '法蘭西萬歲！'],
 ],
 '義軍': [
  ['今天，我們就要結束這場戰爭！', '奪回屬於我們的東西——', '為了意大利，為了薩伏依！', '上刺刀，前進！'],
  ['群山之上，戰火燃起！', '不成仁，便成仁——', '薩伏依萬歲！意大利萬歲！'],
 ],
 '俄軍': [
  ['不要為了沙皇而戰——', '要為了俄羅斯而戰！', '為了被壓迫的弟兄，', '衝上去，終結這場苦難！'],
  ['東線陣地已經突破了！', '讓我們終結哈布斯堡的統治——', '為了俄羅斯母親，前進！'],
 ],
 '紅軍': [
  ['整個世界都聯合起來對抗我們——', '但我們為每一個被迫害者而戰！', '你們壓迫別人的好日子，到頭了！', '為了革命，衝鋒！'],
  ['工人階級沒有祖國，但有敵人！', '把剝削者趕出去——', '為了蘇維埃，前進！'],
 ],
 '奧匈': [
  ['帝國的疆土不容侵犯！', '把這群{e}擊退——', '為了皇帝，為了維也納！', '寸土不讓！'],
  ['各民族的弟兄們，協同作戰！', '守住陣地，反擊敵人！', '為了哈布斯堡的榮耀！'],
 ],
 '鄂圖曼': [
  ['蘇丹的戰士們！', '真主與我們同在——', '守住這片土地，', '讓侵略者付出代價！'],
  ['守住海峽，守住家園！', '把{e}趕下海去！', '為了蘇丹，為了祖國！'],
 ],
 '美軍': [
  ['我們為自由而來！', '讓世界看看合眾國的勇氣——', '把暴政掃進歷史！', '前進！'],
  ['自由不會自己到來，', '需要我們用血與火去爭取！', '衝鋒！為了自由！'],
 ],
 '白軍': [
  ['為了俄羅斯，為了信仰！', '把布爾什維克趕出去——', '志願軍的弟兄們，衝鋒！'],
 ],
}
SFX_FAC = {'德軍': 'charge_de.wav', '英軍': 'charge_en.wav', '法軍': 'charge_fr.wav',
           '義軍': 'charge_it.wav', '俄軍': 'charge_ru.wav', '紅軍': 'charge_soviet.wav'}



# ===== 自定义台词 =====
_CUSTOM = {'t': 0.0, 'data': {}}

def custom_pool(key):
    try:
        import json as _json, os as _os, time as _time
        p = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'custom_lines.json')
        mt = _os.path.getmtime(p)
        if _CUSTOM['t'] != mt:
            _CUSTOM['data'] = _json.load(open(p, encoding='utf-8'))
            _CUSTOM['t'] = mt
        v = _CUSTOM['data'].get(key) or []
        return [x for x in v if isinstance(x, str) and x.strip()]
    except Exception:
        return []

SQUAD_LINES += ['都到齊了嗎，點個名', '彈藥清點一下，不夠的說話', '把頭盔戴好，別露頭', '動作快點，別磨蹭',
 '左邊那挺機槍壓著我們，先解決它', '別一個人往前衝，跟著班走', '手榴彈留著，等我喊', '傷員先拖到後面',
 '前面那個彈坑可以當掩體', '聽我口令再開火', '把煙準備好，我喊就丟', '別戀戰，打完就撤',
 '誰還有水，分一口', '這班我帶，出了事我負責', '都別慌，按訓練的來', '看到目標先報，別亂開槍',
 '把陣地挖深一點，砲彈馬上就來', '對面在試探，別上當', '節省彈藥，三發一組', '夜裡兩人一哨，輪流睡']
SQUAD_SCENES = [
 [('squad', '跟我'), ('soldier', '去哪'), ('squad', '前面'), ('soldier', '前面有人'), ('squad', '所以才去')],
 [('squad', '你左 我右'), ('soldier', '好'), ('squad', '數三下'), ('soldier', '一'), ('squad', '別數了 上')],
 [('squad', '彈匣'), ('soldier', '給'), ('squad', '你自己呢'), ('soldier', '還有'), ('squad', '騙人')],
 [('soldier', '班長 我怕'), ('squad', '別怕'), ('soldier', '真的怕'), ('squad', '怕就抓著我衣服')],
 [('squad', '看那邊'), ('soldier', '看到了'), ('squad', '打'), ('soldier', '打不到'), ('squad', '靠近再打')],
 [('squad', '誰少了'), ('soldier', '阿明'), ('squad', '人呢'), ('soldier', '剛才'), ('squad', '去找')],
 [('squad', '手榴彈'), ('soldier', '扔了'), ('squad', '誰讓你扔的'), ('soldier', '你'), ('squad', '……好 衝')],
 [('soldier', '我腿軟'), ('squad', '蹲一下'), ('soldier', '站不起來'), ('squad', '那就爬')],
 [('squad', '後面'), ('soldier', '什麼'), ('squad', '有人'), ('soldier', '自己人嗎'), ('squad', '不管 開槍')],
 [('squad', '你還有幾發'), ('soldier', '兩發'), ('squad', '我三發'), ('soldier', '夠嗎'), ('squad', '不夠 但得夠')],
 [('soldier', '班長 你會死嗎'), ('squad', '會'), ('soldier', '那我呢'), ('squad', '不知道 別想')],
 [('squad', '走了'), ('soldier', '去哪'), ('squad', '回家'), ('soldier', '現在'), ('squad', '打完就回')],
]

NAT_LEADER += ['把左翼那個缺口補上', '我不管用什麼辦法，守住', '傷亡報一下', '誰還有預備隊',
 '把機槍移到那個坡上', '不要同時暴露三個人', '等他們進三十米再打', '通訊兵，跟我來',
 '砲擊停了就是衝鋒的前兆', '讓第二班頂上去', '把壕溝挖通，別隔著土喊話']
COARSE_LEADER += ['都給我趴下', '誰再抬頭我斃了他', '他媽的，退什麼退', '跟我上，別廢話',
 '這群廢物，白養你們了', '打仗不是請客吃飯', '怕死的現在就滾', '老子帶你們活著回去']
NAT_HQ += ['各部隊按預定時間發起攻擊', '預備隊不許提前投入', '傷亡統計每小時報一次',
 '砲兵準備三輪急襲', '保持無線電靜默', '敵軍突入即封鎖缺口']
ORATORY += ['你們的名字會刻在紀念碑上', '今天我们站在這裡，是為了讓後面的人不必再站',
 '恐懼會傳染，勇氣也會', '這一刻，歷史在看著我們', '把恐懼留給敵人']
SQUAD_LINES += ['別擠在一起，一發砲彈全沒了', '我數一二三，一起衝', '你守左邊，我看右邊',
 '把傷員拖到那個坑裡', '誰的槍卡殼了，我來看看', '彈匣留一個，別打空',
 '等煙散了再動', '看到人先別喊，先看清楚', '你跟著我，別自己跑', '這班就剩我們幾個了',
 '補給上來之前，省著打', '對面在換彈，現在衝']

GRIM_SOLDIER = [
 '頭 沒了',
 '肚子破了 水流出來',
 '他還在抓我手',
 '血 一直噴',
 '按住 按不住',
 '別看 別看',
 '挖不動了',
 '第三個了',
 '這個也不認識',
 '臉沒了',
 '他還在動 別動他',
 '腿 我的腿',
 '冷',
 '我不冷 我不冷',
 '把他蓋上',
 '味道洗不掉',
 '我吐了',
 '我笑了 我真笑了',
 '十七 也可能十八',
 '踩到了 軟的',
 '網上掛著 風一吹就動',
 '燒焦了 認不出',
 '我手上都是',
 '擦不掉',
 '他喊我名字',
 '我不敢回頭',
 '又一車',
 '抬不動了',
 '先挖坑',
 '沒地方放',
 '他們說等等 沒有等',
 '這塊是他的',
 '拼不回去了',
 '頭盔裡還有',
 '別踩',
 '黏的',
 '我鞋底',
 '餵 還活著嗎',
 '沒聲了',
 '眼睛 眼睛閉不上',
 '幫我按著',
 '醫生呢',
 '醫生沒來',
 '担架 担架',
 '放下 放下',
 '我不行了',
 '手 我的手在哪',
 '看不到 我看不到',
 '火 火',
 '往後 往後',
 '別擠 別擠',
 '讓我過去',
 '這是誰',
 '我認識他',
 '他昨天還',
 '算了',
 '閉眼',
 '走吧',
 '快走',
]
GRIM_SCENES = [
 [('squad', '挖'), ('soldier', '挖多深'), ('squad', '挖到看不見'), ('soldier', '……'), ('squad', '快點')],
 [('soldier', '毒氣'), ('squad', '面具 面具'), ('soldier', '沒有 我沒有'), ('squad', '布 捂著'), ('soldier', '班長'), ('squad', '別回頭 跑')],
 [('soldier', '腿 我的腿'), ('squad', '別看'), ('soldier', '看不到'), ('squad', '躺著 別動'), ('soldier', '冷'), ('squad', '撐著')],
 [('squad', '抬'), ('soldier', '抬不動'), ('squad', '兩個人'), ('soldier', '還是抬不動'), ('squad', '那就拖')],
 [('soldier', '他還在動'), ('squad', '別碰'), ('soldier', '他在叫我'), ('squad', '那是風')],
 [('leader', '數字'), ('soldier', '十一'), ('leader', '其他'), ('soldier', '沒回'), ('leader', '……繼續')],
 [('soldier', '這裡全是碎的'), ('squad', '踩著走'), ('soldier', '我踩到了'), ('squad', '別低頭'), ('soldier', '軟的'), ('squad', '走')],
 [('squad', '蓋上'), ('soldier', '蓋不住'), ('squad', '那就挖'), ('soldier', '挖到什麼時候'), ('squad', '挖到沒人再死')],
 [('soldier', '火 火'), ('squad', '往後退'), ('soldier', '他還在裡面'), ('squad', '我知道'), ('soldier', '他還在裡面啊')],
]

ORATORY += ['你們每個人的名字，我都記在心裡', '我們不是為了榮耀，是為了讓後面的人活下去', '把恐懼放下，把槍拿穩',
 '這一刻沒有退路，只有前方', '若今夜要死，也要死在衝鋒的路上', '敵人也是人，但今天他們擋在我們面前',
 '你們已經證明了自己', '不要讓死去的人白白死去', '這一仗打完，我們回家', '歷史不會記住我們的名字，但會記住我們做過的事',
 '把最後一口氣用在向前', '我們沒有選擇，只有前進', '這一刻，我們都是同一個人', '祖國在看著你們',
 '站直了，讓敵人看看我們是什麼人', '我與你們同在，直到最後一人', '別讓恐懼替你做決定',
 '把旗插上去，讓後面的人知道我們在這', '衝鋒號響起時，不要猶豫', '哪怕只剩一個人，也要站著']
NAT_HQ += ['各部隊報告彈藥存量', '砲兵火力準備延長十分鐘', '裝甲預備隊暫不投入', '偵察報告敵軍預備隊位置',
 '各連接替時間提前', '通訊恢復後立即報告', '戰線保持連續，不得留空隙', '衛生隊向後轉移', '補給梯隊分兩路前送',
 '注意敵軍可能的夜間滲透', '各部隊注意節約砲彈', '預備隊準備隨時投入', '指揮所前移一公里', '各連長到我這來開會']


RAW_SOLDIER = ['哎', '娘咧', '哎喲', '疼', '冷', '餓', '渴', '睏', '麻了', '我不行了', '撐不住', '別推我',
 '手抖', '我腿軟', '不敢看', '老天爺', '這啥', '咋還沒完', '我要回家', '有煙沒', '給我口水', '誰在那',
 '別喊了', '操', '娘的', '媽呀', '這他娘的', '咋回事', '啥玩意', '我他娘受不了', '別管我', '讓我躺會',
 '我不想動', '沒勁', '凍死了', '餓死了', '誰有我家裡的信', '我想上廁所', '這鞋濕透了', '別擠']
SOLDIER_GENERIC = [
 '腿麻了',
 '誰替我站會',
 '這壕溝比廁所還臭',
 '手凍僵了',
 '槍栓拉不動',
 '有口水嗎',
 '我先蹲會',
 '別擋我',
 '讓讓',
 '這土是濕的',
 '鞋進水了',
 '襪子能擰出水',
 '脖子癢',
 '頭盔歪了',
 '誰拿了我飯盒',
 '今天幾號',
 '天還沒黑啊',
 '這砲打的',
 '耳朵嗡嗡的',
 '我聽不見你說話',
 '你說啥',
 '大點聲',
 '有菸嗎',
 '火柴濕了',
 '誰有火',
 '這味道',
 '聞到沒',
 '什麼味',
 '有老鼠',
 '剛才那個影子',
 '我沒動',
 '不是我',
 '別看我',
 '我不想站哨',
 '睏死了',
 '讓我靠一下',
 '就一下',
 '撐著',
 '別睡',
 '醒醒',
 '起來',
 '換班了嗎',
 '該換班了吧',
 '後面的車',
 '補給來了嗎',
 '沒有',
 '又沒有',
 '水呢',
 '渴',
 '忍忍',
 '忍不了',
 '這鞋不是我的',
 '誰的襪子',
 '我腳爛了',
 '手裂了',
 '血乾了',
 '洗不掉',
 '這泥',
 '陷進去了',
 '拉我一把',
]

GRIM_SCENES += [
 [('soldier','他沒了'),('squad','嗯'),('soldier','他剛才還在'),('squad','我知道'),('soldier','那現在'),('squad','現在挖坑')],
 [('squad','還有氣嗎'),('soldier','沒有'),('squad','摸摸脖子'),('soldier','不用摸了'),('squad','摸摸')],
 [('soldier','水 水'),('squad','沒水了'),('soldier','就一口'),('squad','……沒有了'),('soldier','哦')],
 [('squad','把他名字記下來'),('soldier','叫什麼'),('squad','不知道'),('soldier','那記什麼'),('squad','記個數')],
 [('soldier','我手抖'),('squad','正常'),('soldier','停不下來'),('squad','打完就停了'),('soldier','要是打不完呢')],
 [('hq','還能守多久'),('leader','報告 不知道'),('hq','估計'),('leader','估計守不到天黑'),('hq','……知道了')],
]

SOLDIER_GENERIC += ['耳朵裡一直響','我聽不清','眼睛進土了','擦一下','誰幫我擦','我沒勁了','讓我自己待會',
 '這牆能擋住嗎','躲後面','別露頭','我腳麻了','站起來就軟','誰拉我','後面什麼聲音','別回頭',
 '這天氣','冷得刺骨','雪進靴子了','我手沒知覺','摸一下','還有知覺嗎','沒有','我不想動','讓我在這躺會',
 '就一會','補給車','看見了嗎','沒看見','又騙人','我餓','餓得發抖','有吃的嗎','半塊餅','分我點']
RAW_SOLDIER += ['哎喲','疼','麻','冷','抖','抖不停','我不敢','不敢看','別逼我','我不去','讓我去死算了',
 '娘','娘啊','娘咧','老天','老天爺','這啥','啥玩意','咋整','咋辦','完了','全完了','沒救了',
 '我想回家','我想我媽','別提了','別問了','別說話','讓我靜會','吵','太吵','閉會嘴']
COARSE_SOLDIER += ['他媽','操他媽','幹','幹這行','誰他媽','別他媽','他娘的','娘的','這破','破東西',
 '爛仗','這爛仗','不打了','愛咋咋地','老子不伺候','誰愛打誰打']
GRIM_SOLDIER += ['他沒了','這個也沒了','還有氣嗎','沒有','摸摸','不用摸','凉了','硬了','蓋上','蓋不住',
 '挖','挖深點','不夠深','再挖','手','他的手','別碰','我來','我自己來','眼睛','閉不上','幫我按',
 '血','都是血','擦掉','擦不掉','這塊','拼不回去','算了','不拼了','埋了','埋一起','數','數不清']
SCENES += [
 [('soldier','長官 對面沒動靜'),('leader','安靜多久了'),('soldier','一會'),('leader','越安靜越不對')],
 [('soldier','我想上廁所'),('leader','去'),('soldier','不敢'),('leader','那就憋著')],
 [('leader','你哪來的'),('soldier','後面補上來的'),('leader','後面還有人嗎'),('soldier','沒了')],
 [('soldier','我們挖到他們下面了'),('leader','怎麼知道'),('soldier','聽見說話'),('leader','扔雷')],
 [('hq','還有多少人'),('leader','一屋子'),('hq','具體'),('leader','十幾個吧'),('hq','行')],
 [('soldier','他打呼'),('leader','讓他睡'),('soldier','太響了'),('leader','那你去守夜')],
 [('soldier','我的煙'),('leader','撿回來'),('soldier','掉在壕溝外'),('leader','那就別抽')],
 [('soldier','長官 他搶我東西'),('leader','搶什麼'),('soldier','餅'),('leader','分一半 都別吵')],
 [('soldier','對面又在打掃戰場'),('leader','別管'),('soldier','他們把我們的拖走了'),('leader','別看')],
 [('leader','誰動了我的水壺'),('soldier','不是我'),('leader','那就沒人'),('soldier','……是我 對不起')],
 [('soldier','我剛才以為他是我哥'),('leader','嗯'),('soldier','結果不是'),('leader','打仗別亂認人')],
 [('soldier','我能睡會嗎'),('leader','十分鐘'),('soldier','太短'),('leader','五分鐘')],
 [('soldier','我們在守什麼'),('leader','一個點'),('soldier','值得嗎'),('leader','上面說值得')],
 [('soldier','他死了他媽怎麼知道'),('leader','會有人寫信'),('soldier','誰寫'),('leader','我寫')],
 [('hq','推進到河邊'),('leader','过不去'),('hq','想办法'),('leader','橋沒了'),('hq','……等命令')],
]
SQUAD_SCENES += [
 [('squad','走'),('soldier','去哪'),('squad','不知道 往前'),('soldier','前面沒人'),('squad','那就我們當第一個')],
 [('squad','還有子彈嗎'),('soldier','沒了'),('squad','刺刀'),('soldier','沒有刺刀'),('squad','那撿石頭')],
 [('soldier','班長 我走不動'),('squad','走不動就爬'),('soldier','爬不動'),('squad','那我背你')],
 [('squad','看住他'),('soldier','他快不行了'),('squad','看住'),('soldier','知道了')],
 [('squad','我叫你們別丟手榴彈'),('soldier','沒丟'),('squad','那是誰'),('soldier','對面丟的'),('squad','……好')],
 [('squad','你幾歲'),('soldier','十七'),('squad','十七'),('soldier','怎麼了'),('squad','沒事')],
 [('soldier','班長 後面沒人了'),('squad','那就我們守'),('soldier','守多久'),('squad','一直守')],
 [('squad','撤'),('soldier','不守了'),('squad','不守了'),('soldier','那前面的呢'),('squad','……走')],
 [('squad','把槍給我'),('soldier','為什麼'),('squad','你手在抖'),('soldier','我能打')],
 [('squad','回家以後'),('soldier','嗯'),('squad','你想幹嘛'),('soldier','睡覺'),('squad','我也是')],
]
GRIM_SCENES += [
 [('soldier','他嘴還在動'),('squad','別聽了'),('soldier','他在說話'),('squad','那是氣'),('soldier','哦')],
 [('squad','抬腳'),('soldier','抬不動'),('squad','那我拖'),('soldier','別拖 疼'),('squad','那就抬')],
 [('soldier','他眼睛睜著'),('squad','闔上'),('soldier','闔不上'),('squad','用手')],
 [('soldier','這水是紅的'),('squad','別喝'),('soldier','我渴'),('squad','別喝')],
 [('soldier','我找不到他的腿'),('squad','別找了'),('soldier','要埋一起'),('squad','那就一起埋')],
 [('soldier','他還在燒'),('squad','走開'),('soldier','那是人'),('squad','以前是')],
 [('squad','數一下'),('soldier','一 二 三'),('squad','繼續'),('soldier','數不清'),('squad','那就別數')],
 [('soldier','我手上'),('squad','洗洗'),('soldier','洗不掉'),('squad','那就這樣')],
]

SOLDIER_GENERIC += ['霧好大 看不見','前面什麼也看不清','這霧散了就衝','雨停了','還在滴','壕溝裡都是泥',
 '腳拔不出來','誰拉我一把','我靴子陷進去了','吃飯了','什麼飯','罐頭','又是罐頭','有熱的嗎',
 '沒有','那算了','我這有半塊麵包','分我','拿','謝了','別謝','吃完繼續']
RAW_SOLDIER += ['霧','看不見','啥也看不見','別動','有動靜','聽','聽到了嗎','沒有','我耳朵','嗡',
 '又開始了','砲','趴下','趴','別站起來','別抬頭','低一點','再低一點','過來','快點']
COARSE_SOLDIER += ['這霧','鬼天氣','操 看不見','他娘的','誰在動','別他媽動','打不著','瞎打',
 '這砲真煩','炸個沒完']
GRIM_SOLDIER += ['霧裡有人喊','別答應','為什麼','那不是我','是誰','不知道','別出聲','他在找','找什麼',
 '找人','誰','不知道','別動','別呼吸','走了嗎','好像','不確定','別抬頭']
SCENES += [
 [('soldier','霧太大了'),('leader','別亂走'),('soldier','看不見'),('leader','那就別走')],
 [('soldier','我聽到有人在叫'),('leader','哪邊'),('soldier','霧裡'),('leader','別答應')],
 [('soldier','我們是不是走錯方向了'),('leader','不知道'),('soldier','那怎麼辦'),('leader','停下來等霧散')],
 [('soldier','霧裡有影子'),('leader','幾個人'),('soldier','看不清'),('leader','槍抬起來 別開')],
 [('leader','點名'),('soldier','一'),('leader','二'),('soldier','三'),('leader','第四個呢'),('soldier','霧裡走丟了')],
 [('soldier','我們在繞圈'),('leader','沒有'),('soldier','那棵樹我見過'),('leader','樹都長一樣')],
 [('soldier','前面有聲音'),('leader','自己人'),('soldier','萬一不是'),('leader','喊一聲')],
 [('soldier','霧散了'),('leader','準備'),('soldier','對面也看見我們了'),('leader','那就開打')],
 [('hq','報告位置'),('leader','霧裡 座標不清'),('hq','大概方向'),('leader','東 但不敢確定'),('hq','……小心')],
 [('soldier','我剛才差點開槍打到自己人'),('leader','差點就是沒打'),('soldier','差一點'),('leader','下次看清楚')],
 [('soldier','這種天打仗'),('leader','哪種天都得打'),('soldier','那倒是'),('leader','安靜點')],
 [('soldier','有人哭了'),('leader','誰'),('soldier','霧裡 聽不出'),('leader','別管')],
 [('soldier','我摸到一個人'),('leader','自己人嗎'),('soldier','冷的'),('leader','……放開 走')],
 [('soldier','我們還要走多久'),('leader','走到有人打我們為止'),('soldier','哦'),('leader','別出聲')],
 [('soldier','霧裡有燈'),('leader','那是他們的'),('soldier','怎麼辦'),('leader','繞開')],
 [('soldier','我看不見你了'),('leader','我在這 抓著我的腰帶'),('soldier','抓到了'),('leader','別放手')],
 [('soldier','剛才有人拍我肩'),('leader','不是我'),('soldier','那是誰'),('leader','別回頭 走')],
 [('soldier','我們是不是被包圍了'),('leader','霧裡看不出'),('soldier','那要不要退'),('leader','先別動')],
 [('hq','霧散之後推進'),('leader','明白'),('soldier','什麼時候散'),('leader','問天去')],
 [('soldier','我腳邊有人'),('leader','別踩'),('soldier','已經踩了'),('leader','那就走開')],
]
SQUAD_SCENES += [
 [('squad','抓好繩子'),('soldier','繩子斷了'),('squad','那就抓前面的人'),('soldier','抓到了')],
 [('squad','數人頭'),('soldier','一 二 三 四'),('squad','少一個'),('soldier','剛才還在')],
 [('squad','霧裡別開槍'),('soldier','為什麼'),('squad','會暴露位置'),('soldier','知道了')],
 [('soldier','班長你在哪'),('squad','這'),('soldier','看不到'),('squad','聽聲音走')],
 [('squad','我們回頭'),('soldier','為什麼'),('squad','這不是我們的路'),('soldier','好')],
 [('squad','趴下'),('soldier','有人嗎'),('squad','別問'),('soldier','好')],
 [('soldier','我怕霧'),('squad','都怕'),('soldier','你看不見還不怕'),('squad','我更怕')],
 [('squad','你跟著我腳印走'),('soldier','看不見腳印'),('squad','那就聽聲音')],
 [('squad','把刺刀上好'),('soldier','上好了'),('squad','別亂刺'),('soldier','知道')],
 [('squad','前面好像塌了'),('soldier','過不去嗎'),('squad','繞'),('soldier','繞多遠'),('squad','不知道')],
]
GRIM_SCENES += [
 [('soldier','霧裡那個人一直站在那'),('squad','那不是人'),('soldier','那是什麼'),('squad','別過去')],
 [('soldier','我摸到他的臉'),('squad','冷嗎'),('soldier','冷'),('squad','那就對了')],
 [('soldier','他在霧裡喊我名字'),('squad','別答應'),('soldier','他知道我名字'),('squad','那是風')],
 [('soldier','這裡死了多少人'),('squad','霧散了才知道'),('soldier','那霧要是一直不散呢'),('squad','那就別知道')],
]

SCENES += [
 [('soldier','長官 我們在凡爾登打了多久'),('leader','很久了'),('soldier','還要多久'),('leader','打到他們放棄')],
 [('soldier','75 炮又響了'),('leader','那是我們自己的'),('soldier','聽起來近'),('leader','那就趴下')],
 [('soldier','阿爾及利亞的弟兄呢'),('leader','在左邊'),('soldier','他們真敢衝'),('leader','他們沒得選')],
 [('soldier','我的靴子爛了'),('leader','大家都爛'),('soldier','那我光腳'),('leader','隨你')],
 [('leader','把葡萄酒拿出來'),('soldier','現在'),('leader','打完這波再說'),('soldier','那就留著')],
 [('soldier','對面又上來了'),('leader','讓他們靠近'),('soldier','多近'),('leader','能看見臉')],
]

FACTION_SOLDIER = {
 '德軍': ['德意志不會輸', '為了皇帝', '把他們趕回去', '我們的炮比他們多', '紀律 紀律 還是紀律',
        '普魯士的榮耀', '別讓家鄉丟臉', '我們是來贏的'],
 '英軍': ['為了國王', '天佑英王', '喝茶的時間都沒有', '我們守得住', '大英帝國不會退',
        '該死的泥', '家信寄出去了嗎', '再撐一會'],
 '法軍': ['為了法蘭西', '他們過不了凡爾登', '75 炮在我們這邊', '阿爾及利亞的弟兄頂上',
        '決不投降', '把他們趕出去', '馬恩河我們贏過一次', '再贏一次'],
 '美軍': ['為了自由', '我們來晚了但不會輸', '回家之前打贏', '自由不是免費的',
        '兄弟們跟上', '星條旗不倒', '我們是來結束戰爭的'],
 '鄂圖曼': ['為了蘇丹', '真主保佑', '守住海峽', '英國佬過不來', '我們的土地',
         '別退 這是家', '打完就能回鄉'],
 '義軍': ['為了意大利', '薩伏依萬歲', '山是我們的', '別讓他們上山', '阿爾卑斯的孩子不怕',
        '再衝一次', '我們守得住山口'],
 '奧匈': ['為了皇帝', '帝國不會散', '各民族一起打', '守住陣地', '維也納在看著我們',
        '別讓斯拉夫人笑話', '再頂一會'],
 '俄軍': ['為了俄羅斯', '為了沙皇', '人多就是優勢', '衝上去', '冬天是我們的盟友',
        '母親在等我們', '別退 後面是家'],
 '紅軍': ['為了蘇維埃', '剝削者的日子到頭了', '工人階級衝', '同志們跟上', '革命不會輸',
        '為了列寧', '我們沒有退路'],
 '白軍': ['為了俄羅斯', '為了信仰', '志願軍不退', '把紅匪趕出去', '上帝與我們同在',
        '再撐一下', '為了家鄉'],
}

MAP_ATTACK = {
 '蒙特格拉帕': '義軍', '凡爾登高地': '德軍', '阿爾貢森林': '美軍', '亞眠': '英軍',
 '法歐堡': '英軍', '西奈沙漠': '鄂圖曼', '蘇伊士': '英軍', '阿奇貝': '英軍',
 '卡波雷托': '奧匈', '察里津': '紅軍', '加利西亞': '俄軍', '蘇瓦松': '法軍',
 '帕斯尚爾': '英軍', '索姆河': '英軍', '聖康坦疤痕': '德軍', '舞廳': '美軍',
 '阿爾比恩': '德軍', '赫爾戈蘭灣': '英軍', '沃爾加河畔': '紅軍', '布魯姆': '英軍',
 '尼維爾之夜': '法軍', '法奧堡壘': '法軍', '河口': '英軍',
}
FACTION_HQ_EXTRA = {
 '德軍': ['突擊群注意保持隊形', '砲兵準備下一輪急襲'],
 '英軍': ['坦克縱隊前移，步兵跟進', '保持戰線連續'],
 '法軍': ['75 炮延長射擊五分鐘', '殖民地部隊準備側擊', '凡爾登一步不退'],
 '美軍': ['分隊包抄，機槍壓制', '按時間表推進'],
 '鄂圖曼': ['依托地形阻擊', '節約彈藥'],
 '義軍': ['山地部隊沿脊線推進', '炮火掩護步兵'],
 '奧匈': ['預備隊待命', '鞏固防線'],
 '俄軍': ['以兵力優勢壓上', '騎兵側擊'],
 '紅軍': ['政治委員帶頭衝鋒', '近戰解決'],
 '白軍': ['固守要點', '騎兵機動'],
}

MATCHUPS = {
 '德軍': ['英軍', '法軍', '美軍', '俄軍', '義軍'],
 '英軍': ['德軍', '鄂圖曼'],
 '法軍': ['德軍'],
 '美軍': ['德軍'],
 '鄂圖曼': ['英軍', '俄軍'],
 '義軍': ['奧匈'],
 '奧匈': ['義軍', '俄軍', '塞軍'],
 '俄軍': ['奧匈', '德軍', '鄂圖曼'],
 '紅軍': ['白軍'],
 '白軍': ['紅軍'],
 '塞軍': ['奧匈'],
}

FACTION_SOLDIER['德軍'] += ['MP18 真好使','鋼盔擋了一下','我們的砲兵準','把英國佬趕回海裡','突擊群跟我走','手榴彈準備']
FACTION_SOLDIER['英軍'] += ['Lee-Enfield 手感好','Brodie 盔救命','茶還沒喝完','德國佬機槍真煩','坦克掩護我們','保持戰線']
FACTION_SOLDIER['法軍'] += ['75 炮又響了','Adrian 盔擋碎片','凡爾登不會丟','阿爾及利亞弟兄在左邊','刺刀上好','為了法蘭西']
FACTION_SOLDIER['美軍'] += ['我們剛到','春田步槍好使','自由萬歲','德國佬嘗嘗這個','跟上 別掉隊','星條旗']
FACTION_SOLDIER['鄂圖曼'] += ['Mauser 打得準','守住海峽','英國佬登陸了','真主保佑','別退 這是家','我們的土地']
FACTION_SOLDIER['義軍'] += ['山上冷','Bersaglieri 跑得快','薩伏依','奧匈又上來了','守住山口','義大利萬歲']
FACTION_SOLDIER['奧匈'] += ['Steyr 好槍','帝國太大了','守住這條線','俄國人不怕死','各民族一起','為了皇帝']
FACTION_SOLDIER['俄軍'] += ['Mosin 結實','我們人多','冬天幫我們','沙皇在看著','為了俄羅斯','別退']
FACTION_SOLDIER['紅軍'] += ['工人階級','同志','剝削者','革命','為了蘇維埃','沒有退路']
FACTION_SOLDIER['白軍'] += ['為了俄羅斯','志願軍','紅匪','上帝與我們','守住','為了信仰']
LEADER_REPORT['德軍'] += ['報告：突擊群已集結完畢','報告：請求煙霧彈掩護']
LEADER_REPORT['英軍'] += ['報告：坦克縱隊已就位','報告：需要炮火延伸']
LEADER_REPORT['法軍'] += ['報告：75 炮待命','報告：殖民地連已抵達']
LEADER_REPORT['美軍'] += ['報告：分隊已展開','報告：機槍組就位']
LEADER_REPORT['鄂圖曼'] += ['報告：通道已布雷','報告：彈藥告急']
LEADER_REPORT['義軍'] += ['報告：山地連已攀上側翼','報告：請求炮火壓制']
LEADER_REPORT['奧匈'] += ['報告：預備隊待命','報告：防線有缺口']
LEADER_REPORT['俄軍'] += ['報告：騎兵已出擊','報告：兵力優勢在我']
LEADER_REPORT['紅軍'] += ['報告：突擊隊準備好','報告：政委在陣地']
LEADER_REPORT['白軍'] += ['報告：騎兵機動中','報告：據點仍在我手']
HQ_INTRO['德軍'] += ['突擊群與火力組交替推進','保持無線電靜默']
HQ_INTRO['英軍'] += ['坦克先行，步兵跟隨','維持戰線連續']
HQ_INTRO['法軍'] += ['75 炮先行压制，步兵突擊','殖民地部隊側翼包抄']
HQ_INTRO['美軍'] += ['分隊包抄，火力壓制','按時間表推進']
HQ_INTRO['鄂圖曼'] += ['依托地形節節阻擊','節約彈藥']
HQ_INTRO['義軍'] += ['沿山脊推進','炮兵掩護']
HQ_INTRO['奧匈'] += ['鞏固防線','預備隊待命']
HQ_INTRO['俄軍'] += ['集中兵力突破','騎兵側擊']
HQ_INTRO['紅軍'] += ['政委帶頭衝鋒','近戰解決']
HQ_INTRO['白軍'] += ['固守要點','騎兵支援']
SCENES += [
 [('soldier','MP18 真好使'),('leader','別浪費子彈'),('soldier','知道了'),('leader','往前')],
 [('soldier','坦克掩護我們'),('leader','跟上坦克'),('soldier','太快了'),('leader','那就跑')],
 [('soldier','75 炮在打'),('leader','那是我們的'),('soldier','聽起來很近'),('leader','趴下')],
 [('soldier','我們剛到'),('leader','那就別急'),('soldier','對面已經打過來了'),('leader','那就急著打')],
 [('soldier','守住海峽'),('leader','誰也過不來'),('soldier','他們在登陸'),('leader','打回去')],
 [('soldier','山上太冷'),('leader','習慣就好'),('soldier','習慣不了'),('leader','那就撐著')],
 [('soldier','俄國人不怕死'),('leader','我們也不怕'),('soldier','他們人比我們多'),('leader','那就打準點')],
 [('soldier','冬天幫我們'),('leader','也幫他們'),('soldier','那怎麼辦'),('leader','穿厚點')],
 [('soldier','同志 彈藥沒了'),('leader','去敵人那拿'),('soldier','怎麼拿'),('leader','衝上去拿')],
 [('soldier','志願軍還有多少人'),('leader','夠用'),('soldier','多少'),('leader','別問')],
]

FACTION_SOLDIER['德軍'] += ['風暴突擊隊跟我','火焰噴射器上','我們的机枪压住了','把他們逼回去','彈藥節約','别讓法國佬靠近']
FACTION_SOLDIER['英軍'] += ['路易斯機槍架好','殖民地弟兄在右邊','我們的海軍會來','別讓德國人過河','衝過去','該死的泥']
FACTION_SOLDIER['法軍'] += ['75 炮繼續打','阿爾及利亞人衝了','殖民地部隊在側翼','我們不退','凡爾登是我們的','聖女保佑']
FACTION_SOLDIER['美軍'] += ['我們來晚了','德國佬尝尝霰彈','跟著我','掩護那輛車','我們是美國人','回家前打贏']
FACTION_SOLDIER['鄂圖曼'] += ['蘇丹的子民','守住加利波利','英國艦隊來了','別退 这是家','我們人多','真主至大']
FACTION_SOLDIER['義軍'] += ['山道很窄','別讓他們上山','薩伏依的子弟','阿爾卑斯的孩子','刺刀','衝上山脊']
FACTION_SOLDIER['奧匈'] += ['各民族一起打','Steyr 上膛','守住維也納','別讓俄國人過','我們是帝國','頂住']
FACTION_SOLDIER['俄軍'] += ['衝上去 人多','冬天會幫我们','别怕炮','為了沙皇','為了俄羅斯','別退後']
FACTION_SOLDIER['紅軍'] += ['工人衝鋒','為了列寧','剝削者完了','同志們','革命萬歲','我們沒有祖國']
FACTION_SOLDIER['白軍'] += ['志願軍衝','為了俄羅斯','上帝保佑','紅匪要來了','守住','為了信仰']
LEADER_REPORT['德軍'] += ['報告：火焰噴射器準備好','報告：突擊群傷亡過半']
LEADER_REPORT['英軍'] += ['報告：坦克抛锚了','報告：需要彈藥補給']
LEADER_REPORT['法軍'] += ['報告：75 炮炮管過熱','報告：殖民地步兵傷亡大']
LEADER_REPORT['美軍'] += ['報告：登陸完成','報告：需要機槍彈']
LEADER_REPORT['鄂圖曼'] += ['報告：海灘敵軍被擊退','報告：補給線被切斷']
LEADER_REPORT['義軍'] += ['報告：山脊已佔領','報告：傷員下不來']
LEADER_REPORT['奧匈'] += ['報告：防線被突破','報告：騎兵請求支援']
LEADER_REPORT['俄軍'] += ['報告：騎兵衝鋒失敗','報告：彈藥不足']
LEADER_REPORT['紅軍'] += ['報告：政委負傷','報告：突擊隊全滅']
LEADER_REPORT['白軍'] += ['報告：陣地失守','報告：請求預備隊']
SCENES += [
 [('soldier','火焰噴射器'),('leader','別燒到自己'),('soldier','知道了'),('leader','上')],
 [('soldier','坦克抛锚了'),('leader','修'),('soldier','修不好'),('leader','那就炸了它')],
 [('soldier','我們在登陸'),('leader','快點上'),('soldier','水太深'),('leader','游過去')],
 [('soldier','山脊拿下了'),('leader','真的'),('soldier','真的'),('leader','傷員呢'),('soldier','下不來')],
 [('soldier','騎兵衝鋒失敗了'),('leader','人呢'),('soldier','沒回来'),('leader','……繼續')],
 [('soldier','政委負傷了'),('leader','誰帶隊'),('soldier','我'),('leader','那就帶')],
 [('soldier','陣地失守了'),('leader','谁守的'),('soldier','我们'),('leader','那就抢回来')],
 [('soldier','我們的補給線斷了'),('leader','多久'),('soldier','不知道'),('leader','省着用')],
 [('soldier','對面火焰兵上來了'),('leader','後退'),('soldier','後面是牆'),('leader','那就打')],
 [('soldier','我們還有多少人'),('leader','够用'),('soldier','多少'),('leader','够用就行')],
]

MAP_TERRAIN = {
 '凡爾登高地': ['這泥能吞人','彈坑一個接一個','砲擊沒停過','又是德軍衝鋒','法蘭西不會退','地上還是軟的'],
 '索姆河': ['鐵絲網過不去','無人區太寬了','壕溝裡全是水','坦克在後面','英軍的砲擊真猛','爬出去就是死'],
 '阿爾貢森林': ['樹太密 看不遠','林子裡有人','別迷路','樹枝全斷了','這裡打不了砲','聽聲音辨方向'],
 '西奈沙漠': ['沙子進眼睛','熱得喘不上氣','水壺見底了','騎兵在遠處','沙丘後面有人','這片沙灘太開闊'],
 '亞眠': ['街道太窄','房子裡有人','巷戰最難打','鐵路那邊有動靜','窗口有狙','別在街中間'],
 '蒙特格拉帕': ['山上風大','雪線就在上面','纜車被炸了','高地拿不下來','山道太窄','往下看腿軟'],
 '察里津': ['伏爾加河在後面','碼頭全是人','巷戰打到屋裡','河面結冰了','補給過不來','別退 那就是河'],
 '帕斯尚爾': ['泥到腰','彈坑都是水','下雨沒停過','人陷進去出不來','這地方根本不該打仗','路都沒了'],
 '卡波雷托': ['山谷裡全是毒氣','義軍退了','山霧太大','砲擊在山谷回響','別往低處走','往上爬'],
 '蘇瓦松': ['教堂塌了','廢墟裡有人','街上都是磚','視野太開闊','屋頂有狙'],
 '加利西亞': ['平原太開闊','騎兵衝過來了','沒有掩體','麥田裡有人','砲擊覆蓋整片'],
 '阿爾比恩': ['海島風大','登陸艇還沒到','沙灘上全是人','懸崖上有机槍','海水太冷'],
}
MAP_SCENES = {
 '凡爾登高地': [[('soldier','這泥裡有東西'),('leader','別挖'),('soldier','好像是手'),('leader','那就別挖了')]],
 '索姆河': [[('soldier','鐵絲網剪不斷'),('leader','用身體壓'),('soldier','什麼'),('leader','開玩笑 找爆破筒')]],
 '阿爾貢森林': [[('soldier','我們迷路了'),('leader','看太陽'),('soldier','沒有太陽'),('leader','那就聽砲聲')]],
 '西奈沙漠': [[('soldier','水沒了'),('leader','還有多少'),('soldier','半壺'),('leader','一人一口')]],
 '蒙特格拉帕': [[('soldier','對面在山上'),('leader','我們也在山上'),('soldier','他們更高'),('leader','那就繞')]],
 '察里津': [[('soldier','後面是河'),('leader','那就別退'),('soldier','會淹死'),('leader','總比被打死好')]],
 '帕斯尚爾': [[('soldier','我陷進去了'),('leader','抓住槍'),('soldier','拉不動'),('leader','兩個人拉')]],
 '卡波雷托': [[('soldier','毒氣'),('leader','往上風处走'),('soldier','哪邊是上風'),('leader','跟著我')]],
 '亞眠': [[('soldier','對面在房子裡'),('leader','扔雷'),('soldier','沒有雷'),('leader','那就繞後')]],
 '加利西亞': [[('soldier','麥田裡有騎兵'),('leader','幾個人'),('soldier','一排'),('leader','上刺刀 別跑')]],
 '蘇瓦松': [[('soldier','教堂後面有人'),('leader','幾個人'),('soldier','看不清'),('leader','別過去 叫炮火')]],
 '阿爾比恩': [[('soldier','沙灘上全是血'),('leader','登陸艇呢'),('soldier','燒了'),('leader','那就往崖上打')]],
}

FACTION_SCENES = {
 '德軍': [
   [('soldier','風暴突擊隊上來了吗'),('leader','他們在左翼集結'),('soldier','我們等不等'),('leader','等炮火 衝鋒隊一上就跟我走')],
   [('soldier','我們的機器槍管打紅了'),('leader','換管子 水呢'),('soldier','灑完了'),('leader','那就省著點打')],
   [('soldier','法國佬的75炮又來了'),('leader','進掩體'),('soldier','來不及了'),('leader','那就趴下')],
 ],
 '英軍': [
   [('soldier','茶還沒喝完就衝鋒'),('leader','喝完 沒人逼你'),('soldier','攻擊時間到了'),('leader','那就帶著杯子衝')],
   [('soldier','路易斯機槍架好了'),('leader','封住那條戰壕'),('soldier','彈盤不夠'),('leader','省著點 點射')],
   [('soldier','坦克陷進去了'),('leader','步兵先上'),('soldier','我們就被當靶子'),('leader','那就是你的命')],
 ],
 '法軍': [
   [('soldier','阿爾及利亞弟兄在右邊'),('leader','別讓他們獨自頂著'),('soldier','我們傷亡太大了'),('leader','凡爾登不會丟')],
   [('soldier','75炮打錯了地方'),('leader','自己人'),('soldier','不知道'),('leader','……繼續打')],
 ],
 '美軍': [
   [('soldier','我們才剛到'),('leader','管你剛到多久 上去'),('soldier','彈藥單位還是英制的'),('leader','那就按英制的打')],
   [('soldier','德國佬的機槍在動'),('leader','壓住他'),('soldier','我們沒炮'),('leader','用步槍 用命')],
 ],
 '義軍': [
   [('soldier','山道太窄了'),('leader','那就一個接一個'),('soldier','對面在山上扔石頭'),('leader','扔石頭說明他們沒彈藥了')],
   [('soldier','薩伏依的弟兄倒在雪裡'),('leader','別停'),('soldier','他還在動'),('leader','……抬上 繼續走')],
 ],
 '奧匈': [
   [('soldier','我們連裡有七種話'),('leader','那就用德語下命令'),('soldier','他們聽不懂'),('leader','手指著方向總懂')],
   [('soldier','俄國人又壓上來了'),('leader','守住這一點'),('soldier','我們是帝國'),('leader','……跟帝國有什麼關係')],
 ],
 '俄軍': [
   [('soldier','人夠多嗎'),('leader','夠'),('soldier','槍呢'),('leader','……够用')],
   [('soldier','冬天會幫我們'),('leader','也幫敵人'),('soldier','那怎麼辦'),('leader','活到春天')],
 ],
 '鄂圖曼': [
   [('soldier','英國船在對岸'),('leader','別露頭'),('soldier','他們要登陸了'),('leader','等他們上岸再打')],
   [('soldier','水不夠了'),('leader','一人一口'),('soldier','家就在後面'),('leader','所以不能退')],
 ],
 '紅軍': [
   [('soldier','政委說不許退'),('leader','你信嗎'),('soldier','我信'),('leader','那就別退 我這把槍少一顆子彈')],
   [('soldier','工人同志倒下了'),('leader','撿起他的槍'),('soldier','我們沒有祖國'),('leader','那就為了明天')],
 ],
 '白軍': [
   [('soldier','紅軍喊話讓我們投降'),('leader','怎麼說'),('soldier','說給我們麵包'),('leader','……別聽 也別信自己會贏')],
 ],
}

CONQ_SOLDIER = ['A點被搶了','去搶回來','點丟了','我們在丟票','票數不夠了','守住兩個點','他們佔了三個',
 '坦克去A','繞到C','別全擠一個點','點又換手了','我們票還夠','他們快沒票了','守點守點','誰在佔點']
OPS_SOLDIER = ['兵營快掉了','還剩兩個營','進攻方推上來了','守住最後一道','他們突破防線了','補給點丟了',
 '我們營全滅了','新一營上來了','推進到下一區','炮火準備','再頂一輪','沒營了就輸了','守住這個區域',
 '他們在攻我們最後一個點','全軍壓上']
MODE_SCENES_CONQ = [
 [('soldier','A點被搶了'),('leader','去搶回來'),('soldier','幾個人'),('leader','全部')],
 [('soldier','票數不夠了'),('leader','守住兩個點'),('soldier','哪兩個'),('leader','B和C')],
 [('soldier','他們佔了三個點'),('leader','那就打下一個'),('soldier','哪個好打'),('leader','最弱的')],
 [('soldier','坦克去A'),('leader','別全擠一個點'),('soldier','那我們去哪'),('leader','C')],
]
MODE_SCENES_OPS = [
 [('soldier','兵營快掉了'),('leader','還剩幾個營'),('soldier','兩個'),('leader','那就守住')],
 [('soldier','他們突破防線了'),('leader','堵住缺口'),('soldier','拿什麼堵'),('leader','人')],
 [('soldier','我們營全滅了'),('leader','新一營上來了'),('soldier','人呢'),('leader','在後面')],
]
TRAGIC_SOLDIER = [
 '我不想死……我答應女兒很快回去的……',
 '我受不了了！！！我……殺了他，從他的衣袋裡翻出了他女兒的照片，我真是……對不起，對不起……',
 '我不該答應他會活著回來的',
 '我手一直在抖',
 '他才十七歲',
 '他才……十六',
 '他喊了一聲媽媽',
 '他口袋裡有糖',
 '我不敢看他的臉',
 '把他的槍撿起來，繼續',
 '我剛才還在跟他聊天',
 '他昨天還說要請我喝酒',
 '我沒能拉他回來',
 '就差一步',
 '我看著他掉下去的',
 '我們連只剩我們幾個了',
 '我想回家',
 '我想我媽',
 '我想我女兒',
 '她問我什麼時候回去',
 '信寫了沒寄出去',
 '這封信到不了他家了',
 '我寫不下去了',
 '我殺了一個人，他也在發抖',
 '他跟我一樣怕',
 '他也有一個家',
 '他嘴裡喊著誰的名字',
 '我聽見他在祈禱',
 '我聽不懂 但我知道他在求',
 '停火那天我們在唱歌',
 '對面也在唱',
 '昨天我們還踢球 今天互相開槍',
 '泥裡有人在動',
 '我不確定那是不是人',
 '老鼠在吃東西',
 '吃什麼我不敢想',
 '毒氣來了 快跑',
 '我的眼睛……看不清了',
 '我摸到自己血是熱的',
 '我不想死在這',
 '我沒力氣了',
 '讓我睡一會',
 '天怎麼還不亮',
 '又是一個晚上',
 '這條壕溝走了三天還沒走完',
 '腳爛了 但還能走',
 '軍醫說我運氣好',
 '運氣好就少了兩根手指',
 '我數了 這一波又少了七個',
 '我們把他們埋在壕溝後面',
 '沒名字的 只能記個數字',
 '我夢見他在跟我說話',
 '醒了之後壕溝還是壕溝',
 '我寫了一封給我媽的信 沒敢寄',
 '上面寫了我很好',
 '可我不太好',
 '我看著他的鞋 還很新',
 '新兵鞋都新 人也是新的',
 '第一天上戰場就沒了',
 '他問我怎麼裝子彈 我還沒教完',
 '他死之前還問我這槍會不會後座',
 '別再叫我衝了',
 '我腿軟了',
 '我見到人就想開槍 忍不住',
 '我是不是瘋了',
 '我回不去以前那樣了',
]
GRIM_SOLDIER += TRAGIC_SOLDIER
TRAGIC_SCENES = [
 [('soldier', '我不想死…我答應女兒很快回去的…'), ('leader', '你會回去的'), ('soldier', '你每次都這麼說'), ('leader', '……對不起')],
 [('soldier', '我受不了了！！！我…殺了他，從他的衣袋裡翻出了他女兒的照片，我真是…對不起，對不起…'), ('leader', '把照片放回去'), ('soldier', '我放不回去'), ('leader', '那就帶著 戰爭結束還給他家人')],
 [('soldier', '他才十七歲'), ('leader', '別想'), ('soldier', '他邊跑邊喊媽媽'), ('leader', '……不要說了')],
 [('soldier', '我摸到他還有體溫'), ('leader', '還活著嗎'), ('soldier', '不在了'), ('leader', '蓋上吧')],
 [('soldier', '停火那天對面也在唱歌'), ('leader', '我知道'), ('soldier', '那今天為什麼要打'), ('leader', '不知道')],
 [('soldier', '我把他的信撿起來了'), ('leader', '寫什麼'), ('soldier', '寫給媽媽的'), ('leader', '寄不出去'), ('soldier', '我知道')],
 [('soldier', '他死之前還問我這槍會不會後座'), ('leader', '你怎麼說的'), ('soldier', '我說不會'), ('leader', '……')],
 [('soldier', '我數了 這一波又少了七個'), ('leader', '名字記下來'), ('soldier', '我記不住'), ('leader', '記住一個也算')],
 [('soldier', '我們的鞋都爛了'), ('leader', '還能走嗎'), ('soldier', '能'), ('leader', '那就走')],
 [('soldier', '他口袋裡有張照片'), ('leader', '誰'), ('soldier', '一個女孩'), ('leader', '別看了吧'), ('soldier', '我想知道他是不是跟我一樣')],
]
SCENES += TRAGIC_SCENES
TRAGIC_SOLDIER2 = [
 '手抖得 裝不上',
 '我耳朵 一直響',
 '腳沒知覺了 還能走',
 '別碰我 讓我緩一下',
 '我不敢閉眼 一閉眼就看見他',
 '剛才還在一起抽煙',
 '他嗯了一聲 就沒了',
 '我喊了他三遍',
 '我知道他叫什麼 可是想不起來了',
 '這裡的土都是黑的',
 '不是黑的 是紅的 乾了',
 '我想洗個澡 熱水 就一次',
 '我想吃我媽做的飯',
 '我錢還在我口袋裡 回去也沒人花',
 '她會不會知道我死了',
 '死信誰去送',
 '別讓她知道 就說我失蹤了',
 '我還沒結婚',
 '我連對象都沒有',
 '我十七歲出來打仗',
 '出來的時候我媽哭了一晚上',
 '我沒回頭',
 '現在想回頭了',
 '來不及了',
 '我們都在等一個不打的日子',
 '上面說馬上結束了',
 '去年也這麼說',
 '我們信了三年',
 '我看見他們在退 可他們也像我們',
 '他也抱著槍縮著',
 '我沒忍心開槍',
 '然後他打了我一槍',
 '我現在什麼都想不起來 只聽見心跳',
 '他口袋裡有塊表 還在走',
 '時間還在走 人沒了',
 '天黑了 最怕天黑',
 '夜裡沒人敢睡',
 '誰睡著了 誰可能就醒不來',
 '我做了個夢 夢見大家都回家了',
 '醒了 帳篷還是壕溝',
 '我告訴他別露頭',
 '他不聽',
 '現在安靜了 一直安靜',
 '我越來越不怕死了',
 '怕的是看到別人死',
 '我是殺人犯嗎',
 '不是 是士兵',
 '有什麼區別',
 '我們在互相殺人 然後互相道歉',
 '我快撐不住了',
 '我想抽最後一根煙',
 '要是能活著回去 我再也不打仗',
 '我會天天陪我女兒',
 '我怕我回去的時候她已經不認得我了',
]
GRIM_SOLDIER += TRAGIC_SOLDIER2
SELFISH_LEADER = [
 '閉嘴 往前走',
 '死也要拿下這個點',
 '別管傷員 他們自己會處理',
 '人死光了也給我守著',
 '不夠人就去後面補',
 '你的命不值錢 這個點值錢',
 '我只要點 不要報告',
 '別跟我說死了幾個 說剩幾個',
 '誰退後就斃了誰',
 '把屍體挪開 別擋路',
 '你死是你的命 怪不了誰',
 '他們死了是光榮的',
 '死了正好 缺口省了',
 '我要的是數字好看',
 '報個好數字上去 明白嗎',
 '少跟我講感情 打仗沒感情',
 '哭什麼 站起來繼續',
 '你活著就因為還有用',
 '傷了也得上 這是命令',
 '拿不下這個點 你也不用回來了',
 '講條件的都是逃兵',
 '你的家人自有國家照顧 你只管打',
 '別擋我的路',
 '我不管你是誰 上去',
 '這個點我必須拿下 你們自己想辦法',
 '第一批倒下的不算人 後面再填',
 '這種事問我沒有用',
 '我沒有時間同情你',
 '同情你 誰同情我',
 '誰敢提撤退 誰就是叛徒',
 '我槍斃過退後的人 下一個也可以是你',
 '別讓我看見你往回走',
 '最後一個也能用',
 '我不要藉口',
 '死人不會抱怨',
 '活著的人才能立功',
 '你們的命是國家的 好好想想',
 '後方那些人會記得你們 只要我們拿下',
 '別讓我丟臉',
 '拿下就放假 拿不下就別想著回去',
 '我要結果 不要過程',
 '我已經把你們算進損失了',
 '挺住 至少撐到我拿到戰功',
 '這個點丟了 我拿你是問',
 '別跟我提報傷亡 我看得見',
 '想活命就自己打出來',
 '我這條命是命 你們的也是 但你得聽我的',
]
SQUAD_LINES += SELFISH_LEADER
SELFISH_SCENES = [
 [('soldier', '連長 我們撐不住了'), ('leader', '撐不住也得撐'), ('soldier', '傷員怎麼辦'), ('leader', '死了就別抬了 浪費人力')],
 [('soldier', '我中彈了 讓我下去'), ('leader', '出去就是逃兵'), ('soldier', '我腿斷了'), ('leader', '那就趴著打')],
 [('soldier', '我們只剩八個人'), ('leader', '八個也是兵'), ('soldier', '對面一個營'), ('leader', '那是你的事 我要這個點')],
 [('soldier', '能撤退嗎'), ('leader', '誰說的撤退'), ('soldier', '傷亡太大了'), ('leader', '那就把傷亡數改小')],
 [('soldier', '我弟弟也死了'), ('leader', '我知道了'), ('soldier', '能停一下嗎'), ('leader', '不能')],
 [('soldier', '這條命也是命啊'), ('leader', '打仗哪有命'), ('soldier', '那我為什麼要打'), ('leader', '因為我讓你打')],
 [('soldier', '後面沒人了'), ('leader', '後面沒人前面有'), ('soldier', '前面是死人'), ('leader', '那就站在死人中間打')],
 [('soldier', '我們抬不動他'), ('leader', '那就抬著他一起上'), ('soldier', '他死了'), ('leader', '死了也能擋子彈')],
 [('soldier', '求求你讓我們撤'), ('leader', '你在跟誰講條件'), ('soldier', '我還有家人'), ('leader', '這裡的人都有 不差你一個')],
 [('soldier', '我受不了了'), ('leader', '受不了就死'), ('soldier', '……'), ('leader', '動起來')],
 [('soldier', '我沒有子彈了'), ('leader', '還有刺刀'), ('soldier', '刺刀也斷了'), ('leader', '那用你身上有的')],
 [('soldier', '醫療兵說他沒救了'), ('leader', '別浪費醫療兵'), ('soldier', '他是我們的戰友'), ('leader', '戰友也分有用的沒用的')],
]
SCENES += SELFISH_SCENES
TRAGIC_SCENES2 = [
 [('soldier', '我剛才夢見我回家了'), ('leader', '別說夢'), ('soldier', '為什麼'), ('leader', '說完就不想打了')],
 [('soldier', '你聽 對面在哭'), ('leader', '聽見了'), ('soldier', '怎麼辦'), ('leader', '打仗沒有怎麼辦')],
 [('soldier', '他口袋裡有塊表 還在走'), ('leader', '收著吧'), ('soldier', '該還給他家裡'), ('leader', '你怎麼找得到他家')],
 [('soldier', '我越來越不怕死了'), ('leader', '這是好事'), ('soldier', '不 我怕看見別人死'), ('leader', '……')],
 [('soldier', '上面說馬上就打完了'), ('leader', '嗯'), ('soldier', '你信嗎'), ('leader', '去年也這麼說')],
 [('soldier', '我把他的靴子脫下來了'), ('leader', '你穿'), ('soldier', '他腳還是熱的'), ('leader', '……穿上吧')],
 [('soldier', '我寫信說我很好'), ('leader', '你很好嗎'), ('soldier', '不好'), ('leader', '別把不好寫進去')],
 [('soldier', '一到晚上我就怕'), ('leader', '都怕'), ('soldier', '你怕嗎'), ('leader', '怕 沒人知道')],
 [('soldier', '你聞到沒有'), ('leader', '什麼'), ('soldier', '腐爛的味道'), ('leader', '我們早就習慣了')],
 [('soldier', '我算過了 我們活不過這個月的'), ('leader', '那就把這個月打完'), ('soldier', '然後呢'), ('leader', '然後就知道了')],
]
SCENES += TRAGIC_SCENES2
COARSE_LEADER += SELFISH_LEADER

BAD_SCENE_KEYS = ('跳舞', '招手', '游泳', '發呆', '看風景', '數人')
try:
    SCENES = [sc for sc in SCENES if not any(k in ' '.join([str(x) for x in sc]) for k in BAD_SCENE_KEYS)]
except Exception:
    pass
def _humanize(t, role=''):
    try:
        s = str(t).strip()
    except Exception:
        return t
    if not s or len(s) < 3:
        return s
    s = s.replace('...', '……')
    last = s[-1]
    if last in '。！？…～.!?':
        return s
    q = any(k in s for k in ('嗎', '麼', '什麼', '哪', '幾', '誰', '是不是', '要不要', '能不能', '有沒有', '怎麼', '為何', '為什麼'))
    e = any(k in s for k in ('別', '快', '閉嘴', '不許', '死', '殺', '上', '打', '衝', '滾', '幹', '停', '走', '來', '算'))
    h = sum(ord(c) for c in s) % 10
    if role == 'leader':
        p = '！' if (h < 5 or e) else ('……' if h < 7 else '。')
    elif role == 'hq':
        p = '。' if h < 6 else '！'
    else:
        if q:
            p = '？'
        elif h < 2:
            p = '！'
        elif h < 5:
            p = '……'
        else:
            p = '。'
    if h in (1, 4, 8) and not q and not any(s.endswith(x) for x in ('啊', '吧', '呢', '嘛', '哦', '呀', '啦', '了', '的', '不')):
        s = s + ['啊', '吧', '呢', '嘛'][h % 4]
        if p == '。':
            p = '……'
    return s + p


def _humanize_scene(sc):
    out = []
    for it in sc:
        if isinstance(it, (tuple, list)) and len(it) >= 2:
            out.append((it[0], _humanize(it[1], it[0])))
        else:
            out.append(_humanize(it))
    return out


def _humanize_apply():
    g = globals()
    for n in ('SCENES', 'SQUAD_SCENES', 'GRIM_SCENES'):
        if isinstance(g.get(n), list):
            try:
                g[n] = [_humanize_scene(x) for x in g[n]]
            except Exception:
                pass
    for n in ('SOLDIER_LINES', 'EXTRA_SOLDIER', 'RAW_SOLDIER', 'GRIM_SOLDIER', 'SOLDIER_GENERIC',
              'COARSE_SOLDIER', 'SQUAD_LINES', 'NAT_LEADER', 'COARSE_LEADER', 'NAT_HQ', 'COARSE_HQ',
              'LEADER_REPORT', 'FACTION_SOLDIER', 'TRAGIC_SOLDIER', 'TRAGIC_SOLDIER2', 'SELFISH_LEADER'):
        v = g.get(n)
        if isinstance(v, list):
            g[n] = [_humanize(x) for x in v]
        elif isinstance(v, dict):
            g[n] = {k: [_humanize(x) for x in vv] for k, vv in v.items()}


_humanize_apply()


# ================= 追加内容（v7.29） =================
# ---- 国家/阵营专属士兵台词 ----
_ADD_FACTION_SOLDIER = {
 '德軍': [
  '威廉皇帝的命令傳到我們連了','我們是來贏的 不是來送死的','英國人的機槍在對面','炮擊停了就準備上',
  '這片泥地已經吞了我們一半人','別擠在一起 散開','衝鋒隊先上 我們跟上','補給車又被炸了',
  '我靴子裡全是水','誰還有乾糧','昨天還一起抽煙的人','別管屍體了 往前走',
 ],
 '英軍': [
  '國王陛下會記得我們的','湯米 把頭壓低','劉易斯機槍在左邊','我們的炮打的真準',
  '這裡的泥比家鄉的田還深','茶葉快沒了','別碰那個未爆彈','法國佬在右邊',
  '我們推進到哪了','班長說再頂一輪','無線電壞了','把信寫完吧 也許寄得到',
 ],
 '法軍': [
  '這裡是法蘭西的土地','75炮又開始了','阿爾及利亞弟兄守住左翼','別讓他們過河',
  '凡爾登不會丟','我們在為巴黎流血','你知道嗎 我兒子也上前線了','這村莊我小時候來過',
  '沒子彈了就用刺刀','天主保佑我們','別忘了給家裡寫信','腳都凍麻了',
 ],
 '美軍': [
  '我們大老遠來這裡不是來挖土的','斯普林菲爾德打起來真順','德國佬的貝殼機槍真煩',
  '上尉說今天拿下這個高地','星條旗在哪 我們就跟到哪','我們連的大學生還在背莎士比亞',
  '誰有口香糖','法國村子好安靜','別怕 我們人多','自由不是免費的 我現在信了',
  '在家我還是個農民','給我一條乾淨的繃帶',
 ],
 '鄂圖曼': [
  '這裡是我們的家','英國艦隊在海上','別露頭 他們的狙擊手很準','蘇丹在看著我們',
  '水壺又空了','守住這個山口','我們沒有退路','沙暴要來了 抓緊時間',
  '晚上冷得發抖','把槍擦乾淨 沙進槍機了','昨天還是我站崗','真主保佑',
 ],
 '義軍': [
  '山路太窄 一個跟一個','纜車又被炸斷了','奧匈人就在上面','薩伏依的旗幟不能倒',
  '雪線越過越高了','把重機槍扛上去','這裡的石頭會自己滾','我們為義大利而戰',
  '家書到了 我沒敢拆','別往下看','炸藥包帶夠了嗎','跟我衝上山脊',
 ],
 '奧匈': [
  '各民族都聽得懂德語命令嗎','我們帝國太大了','俄國人又壓過來了','守住這條戰線',
  '把傷員抬到後面','炮彈不多了','這山谷回音好大','別讓義大利人包抄',
  '我們連裡有捷克人 匈牙利人 還有我','補給線被切斷了','上帝和皇帝','再頂一天就好',
 ],
 '俄軍': [
  '我們人多 別怕','莫辛納甘不會卡殼','冬天會幫我們','沙皇的軍官在後面看著',
  '別跑 跑就被打死了','把大衣裹緊','炮兵還有炮彈嗎','這片平原沒有掩體',
  '騎兵在側翼準備','我們為俄羅斯母親而戰','分我一口麵包','往前走 別回頭',
 ],
 '紅軍': [
  '工人同志們 前進','政委說不許退','剝削者就在對面','為了蘇維埃',
  '我們沒有祖國 但我們有明天','這個據點不能丟','誰還有子彈','把旗幟插上去',
  '白軍的騎兵來了','碼頭那邊需要人','別聽謠言 繼續打','我們為工人階級而戰',
 ],
 '白軍': [
  '為了俄羅斯 不是為了某個人','志願軍的弟兄們','紅軍喊話了 別聽','騎兵已就位',
  '守住這個要點','援軍在路上','上帝保佑我們','家鄉還有人在等',
  '我們不能輸','把防線補上','誰看見指揮官了','冬天太冷了',
 ],
}
for _k, _v in _ADD_FACTION_SOLDIER.items():
    FACTION_SOLDIER.setdefault(_k, []).extend(_v)

_ADD_FACTION_HQ = {
 '德軍': ['指揮部：機槍組壓住正面，突擊隊從側翼滲透。','指揮部：炮兵短促急襲後立刻衝鋒，不要等。',
         '指揮部：這一線由我們負責，退後者按軍法處置。'],
 '英軍': ['指揮部：火力與機動交替，逐段推進。','指揮部：茶可以晚點喝，陣地不能晚到。',
         '指揮部：各連保持間距，避免炮兵集火。'],
 '法軍': ['指揮部：75 炮集中打擊敵軍集結點，步兵隨後奪回。','指揮部：我們身後就是祖國，寸土不讓。',
         '指揮部：預備隊只在關鍵時刻投入，別過早打光。'],
 '美軍': ['指揮部：步槍組掩護，機槍壓制，分隊包抄。','指揮部：按時間表推進，通訊保持暢通。',
         '指揮部：我們來得晚，但要贏得早。'],
 '鄂圖曼': ['指揮部：依托地形層層阻擊，別在開闊地硬拼。','指揮部：彈藥節約，等敵人走近再打。',
           '指揮部：守住通道，我們身後是家。'],
 '義軍': ['指揮部：沿山脊隱蔽接敵，攀爬側翼。','指揮部：炮兵掩護，步兵分段突擊。',
         '指揮部：別在山谷裡停留，他們的炮打得準。'],
 '奧匈': ['指揮部：穩住防線，等待預備隊反擊。','指揮部：各民族部隊堅守各自地段，別擅自後撤。',
         '指揮部：炮兵壓制敵軍集結，步兵節約彈藥。'],
 '俄軍': ['指揮部：集中兵力突破一點，騎兵側擊。','指揮部：以人數壓上，炮兵先打亂敵陣。',
         '指揮部：守住陣地到援軍抵達。'],
 '紅軍': ['指揮部：政治委員帶頭，黨員跟我上。','指揮部：集中火力突破一點，不要分散。',
         '指揮部：工人階級沒有退路，守住渡口。'],
 '白軍': ['指揮部：固守要點，騎兵機動支援。','指揮部：保持預備隊，各營聽從統一指揮。',
         '指揮部：紅軍擅長夜襲，晚上警戒加倍。'],
}
for _k, _v in _ADD_FACTION_HQ.items():
    FACTION_HQ_EXTRA.setdefault(_k, []).extend(_v)

# ---- 地图地形/据点台词 ----
_ADD_MAP_TERRAIN = {
 '凡爾登高地': ['這片地是人間地獄','滿地都是彈坑','砲彈把整座山翻過來了','法軍的炮就沒停過',
                '鞋底黏著泥走不動','這裡的水不能喝','我們腳下全是白骨','高地上的機槍又響了'],
 '索姆河': ['無人區寬得看不見頭','坦克陷在彈坑裡','鐵絲網剪了半天','炮擊震得耳朵流血',
            '英軍的炮兵打得真遠','濕泥把腳吸住了','壕溝牆一直塌','中午之前沒人能過去'],
 '阿爾貢森林': ['這林子黑得像半夜','樹枝全被炮彈削斷了','視線只有十幾步','有人在林子裡咳嗽',
                '別踩那個鐵罐','我們迷路了','樹後有動靜','砲彈炸在樹頂上 木屑像雨一樣'],
 '西奈沙漠': ['太陽把鋼盔曬得燙手','水壺只剩一半','熱風裡全是沙','遠處的駱駝隊是敵人的補給',
              '沙丘後面藏著騎兵','機槍卡進沙子了','夜晚會冷到骨頭裡','別在沙地上留下腳印'],
 '亞眠': ['街道被打成廢墟','運河邊有狙擊手','屋子一間一間地搶','火車站的殘骸還在燒',
          '別在街中央停留','地板下面也許有地下室','爆炸把玻璃全震碎了','每一條巷子都要人命'],
 '蒙特格拉帕': ['山上的風像刀子','雪線就在頭頂','纜車站被炸毀了','奧匈人的高地機槍壓著我們',
                '往上爬一步喘三口氣','雲就在腳邊','山道太窄 擔架過不去','石頭後面隨時有人'],
 '察里津': ['伏爾加河就在身後','碼頭被打成蜂窩','巷戰一路打到屋裡','河面開始結冰了',
            '工人武裝守在路口','白軍的騎兵在對岸','糧食不夠了','每一間屋子都是碉堡'],
 '帕斯尚爾': ['泥深到腰','彈坑裡全是水','雨就沒停過','有人陷在泥裡出不來',
              '這地方根本不該打仗','走一步要拔三次腳','冷得手指不聽使喚','屍體被泥吞了一半'],
 '卡波雷托': ['山谷裡的毒氣散不出去','義軍在往後退','霧大得看不見路','砲聲在山谷裡來回滾',
              '往上風處跑','別在低窪地停留','奧匈人的山地兵追上來了','我們要守住山口'],
 '蘇瓦松': ['石頭後面隨時有狙擊手','山丘上的視野很好','教堂只剩半面牆','麥田裡藏著機槍',
            '路邊的彈坑一個接一個','別在開闊地停留','高地又被炮火犁了一遍','這裡的風都帶著焦味'],
 '加利西亞': ['平原一望無際','騎兵衝過來像牆','麥田裡有人','找個土坡當掩體',
              '砲擊覆蓋了整片田野','沒有反斜面的地方','一波接著一波','馬蹄聲越來越近'],
 '阿爾比恩': ['海島上的霧','懸崖上有机槍','登陸艇靠不上岸','海水冷得刺骨',
              '沙灘上全是彈坑','我們的船在燃燒','滑翔機聲音從頭上過','退潮後才能看見雷區'],
 '舞廳': ['舞廳的吊燈碎了一地','樓梯上都是彈殼','二樓的窗戶全沒了','宴會廳被打成了廢墟',
          '鋼琴聲停了','地上還有未乾的酒','地毯下面是空的','每扇門後都可能有人'],
 '法歐堡': ['堡壘的牆太厚了','壕溝裡全是沙','水井又被炸了','英國人的艦炮在轟',
            '這裡是波斯灣的咽喉','堡壘外沒有掩體','風沙打進眼睛裡','再頂一波進攻'],
 '阿奇巴巴': ['這裡的山丘一個接一個','英國人上岸了','機槍架在山脊上','石頭後面有狙擊手',
              '水壺見底了','指揮部叫我們守住這片高地','砲彈把石頭炸成碎片','別往海灘的方向看'],
 '蘇伊士': ['運河邊的戰壕太淺','英國艦隊在海上','我們的補給靠夜裡運','沙子灌進靴子裡',
            '守住這個渡口','騎兵在東邊出現','水比子彈還珍貴','炮擊震得沙丘往下塌'],
 '沃爾加河畔': ['河面像鏡子一樣冷','白軍的騎兵偵察兵在對岸','砲艇又開火了','村莊裡還沒撤完',
                '別站在岸邊','夜裡能聽見船槳聲','糧食要留給傷員','列車裝甲的煙老遠就看見了'],
 '布魯姆': ['這片泥地不斷塌陷','彈坑接連不斷','下雨把戰壕灌滿了','誰把木板鋪好',
            '馬陷進泥裡拉不出來','夜色裡有人在哭','分不清水和泥','再往前就是無人區'],
 '河口': ['退潮後沙洲露出來','水裡泡著屍體','機槍火力覆蓋水面','小船還沒靠岸就被打翻了',
          '泥濘裡埋著鐵絲','別在淺水處停留','潮水一來就沒退路','遠處的炮艇正在靠近'],
 '尼維爾之夜': ['夜色成了唯一的掩護','炮火在遠處閃成一片','工兵在鐵絲網下布雷','別點煙 會暴露位置',
                '我們要在天亮前拿下這條線','傷員都留在後面了','泥濘裡看不見路','這座山丘被炮火削低了一截'],
 '赫爾戈蘭灣': ['海風帶著鹹味','艦炮的聲音沒停過','浪頭打濕了炮膛','水雷的浮標在遠處',
                '燈塔早就熄了','海面上全是煙','別讓敵艦靠過來','甲板上的血被沖洗乾淨'],
 '聖康坦疤痕': ['壕溝線像地上的裂痕','炮兵觀察員在天上','這裡的彈坑可以藏一輛車','誰在鐵絲網那邊',
                '白天屬於炮兵 夜晚屬於步兵','我們必須搶下這個缺口','補給隊上不來','帳篷裡全是咳嗽聲'],
}
for _k, _v in _ADD_MAP_TERRAIN.items():
    MAP_TERRAIN.setdefault(_k, []).extend(_v)

_ADD_MAP_RALLY = {
 '蒙特格拉帕': ['薩伏依的子弟，跟我上山脊！', '把旗插上高地，別讓奧匈人喘氣！'],
 '察里津': ['為了蘇維埃，守住伏爾加河！', '戰鬥到最後一顆子彈！'],
 '帕斯尚爾': ['踩過泥濘，別停下！', '前面就是敵人，衝出這片泥地！'],
 '卡波雷托': ['往上風處走，別讓毒氣追上！', '守住山口，一步也不許退！'],
 '阿爾貢森林': ['穿過這片林子，別掉隊！', '誰拿下林子，誰就拿下這一仗！'],
 '舞廳': ['打穿這座舞廳，別讓他們站穩！', '一間屋子一間屋子地拿下來！'],
 '蘇瓦松': ['拿下那座教堂，衝！', '別讓他們在山丘上喘氣！'],
 '加利西亞': ['騎兵在側翼，步兵跟我衝！', '穿過麥田，別停！'],
 '阿爾比恩': ['往崖上打，把他們趕下海！', '登陸艇靠岸了，別讓敵人緩過神！'],
 '法歐堡': ['打下這座堡壘，控制波斯灣！', '衝進要塞，別在壕溝裡停！'],
 '阿奇巴巴': ['把他們從山脊上攆下去！', '拿下這個高地，就是我們的！'],
 '蘇伊士': ['奪回運河邊的防線！', '別讓英國人跨過這條運河！'],
 '沃爾加河畔': ['守住渡口，寸土不讓！', '白匪過來就打回去！'],
 '布魯姆': ['往前推進，別讓他們在泥裡站住！', '拿下了這片泥地，就是我們贏了！'],
 '河口': ['潮水退了，跟我衝過沙洲！', '別讓敵人的小船靠岸！'],
 '尼維爾之夜': ['天亮了，黎明前拿下這條線！', '這是夜襲，不是撤退，跟我上！'],
 '赫爾戈蘭灣': ['炮口對準敵艦，開火！', '守住海灣，別讓艦隊衝進來！'],
 '聖康坦疤痕': ['把缺口堵上，然後往前打！', '這道疤痕是我們的，別讓給敵人！'],
}
for _k, _v in _ADD_MAP_RALLY.items():
    MAP_RALLY.setdefault(_k, []).extend(_v)

_ADD_MAP_SCENES = {
 '法歐堡': [[('soldier', '堡壘的門打不開'), ('leader', '用炸藥'), ('soldier', '炸藥受潮了'), ('leader', '那就找別的入口')]],
 '阿奇巴巴': [[('soldier', '山脊上機槍太密'), ('leader', '等炮火'), ('soldier', '炮火已經停了'), ('leader', '那就摸上去')]],
 '蘇伊士': [[('soldier', '水壺空了'), ('leader', '從河裡打'), ('soldier', '河裡有血'), ('leader', '煮開再喝')]],
 '沃爾加河畔': [[('soldier', '對岸有騎兵'), ('leader', '幾個人'), ('soldier', '七八個'), ('leader', '別開槍 等他們下馬')]],
 '布魯姆': [[('soldier', '我陷進泥裡了'), ('leader', '抓住槍管'), ('soldier', '越掙扎越深'), ('leader', '別動 我拿木板來')]],
 '河口': [[('soldier', '潮水漲上來了'), ('leader', '往高處退'), ('soldier', '後面是雷區'), ('leader', '那就守著這片沙洲')]],
 '尼維爾之夜': [[('soldier', '天快亮了'), ('leader', '天亮前拿不下就得退'), ('soldier', '我們連只剩一半人'), ('leader', '那就用這一半人打')]],
 '赫爾戈蘭灣': [[('soldier', '敵艦進射程了'), ('leader', '裝穿甲彈'), ('soldier', '炮彈只剩三發'), ('leader', '那就一發一發算著打')]],
 '舞廳': [[('soldier', '舞池底下有動靜'), ('leader', '別站在吊燈下面'), ('soldier', '燈要掉了'), ('leader', '那就讓它掉')]],
 '聖康坦疤痕': [[('soldier', '這個彈坑昨天還是我們的'), ('leader', '今天就不是了'), ('soldier', '晚上再去搶回來'), ('leader', '晚上 我跟你一起去')]],
}
for _k, _v in _ADD_MAP_SCENES.items():
    MAP_SCENES.setdefault(_k, []).extend(_v)

_ADD_FACTION_SCENES = {
 '德軍': [
  [('soldier', '我們的砲兵打光了嗎'), ('leader', '還有最後一輪'), ('soldier', '夠嗎'), ('leader', '夠我們衝一次')],
  [('soldier', '英國人還在喝茶嗎'), ('leader', '你管人家喝什麼'), ('soldier', '我是說他們怎麼還不退'), ('leader', '那就打到他們退')],
 ],
 '英軍': [
  [('soldier', '班長 我們是不是被遺忘了'), ('leader', '沒被遺忘 只是沒人換班'), ('soldier', '那是哪一種'), ('leader', '比較糟的那種')],
  [('soldier', '法國佬說我們動作太慢'), ('leader', '讓他們自己來試試這身裝備'), ('soldier', '要跟他們吵嗎'), ('leader', '省省力氣 留著打球')],
 ],
 '法軍': [
  [('soldier', '凡爾登守得住嗎'), ('leader', '上頭說守得住'), ('soldier', '你信嗎'), ('leader', '我信我們這一連')],
  [('soldier', '殖民地弟兄倒在我們前面了'), ('leader', '把他們的旗撿起來'), ('soldier', '上面有血'), ('leader', '那就更得舉著')],
 ],
 '美軍': [
  [('soldier', '法國人說我們來得太晚'), ('leader', '那就打得讓他們嫌早'), ('soldier', '什麼意思'), ('leader', '打完你就懂了')],
  [('soldier', '這泥比我家的豬圈還臭'), ('leader', '你家養豬'), ('soldier', '養 怎麼了'), ('leader', '難怪你待得住')],
 ],
 '鄂圖曼': [
  [('soldier', '英國艦隊又開炮了'), ('leader', '別數炮彈 數他們還有幾艘船'), ('soldier', '數不清'), ('leader', '那就把數到的打掉')],
  [('soldier', '我腿麻了 站不起來'), ('leader', '那就爬著打'), ('soldier', '能打到敵人嗎'), ('leader', '打得到就夠了')],
 ],
 '義軍': [
  [('soldier', '雪線又降下來了'), ('leader', '比敵人降得快嗎'), ('soldier', '不知道'), ('leader', '那就趁還沒凍僵打上去')],
  [('soldier', '纜車站還有人嗎'), ('leader', '沒了'), ('soldier', '我們還上去嗎'), ('leader', '上 那是唯一的近路')],
 ],
 '奧匈': [
  [('soldier', '德軍聯絡官說我們拖後腿'), ('leader', '他今天在陣地上嗎'), ('soldier', '不在'), ('leader', '那就不算他說的')],
  [('soldier', '捷克兵說他不想打了'), ('leader', '匈牙利兵也這麼說'), ('soldier', '那怎麼辦'), ('leader', '先把這波義大利人打下去 再想家的事')],
 ],
 '俄軍': [
  [('soldier', '軍官在後面拿著手槍'), ('leader', '那是叫我們別退'), ('soldier', '退了他真開槍嗎'), ('leader', '你可以問問已經退過的人')],
  [('soldier', '冬天到底幫哪一邊'), ('leader', '幫活著的人'), ('soldier', '那我們能活到春天嗎'), ('leader', '別想那麼遠 先活到晚上')],
 ],
 '紅軍': [
  [('soldier', '政委講完話了嗎'), ('leader', '講完了'), ('soldier', '那可以衝了嗎'), ('leader', '他講的意思是現在就衝')],
  [('soldier', '白軍那邊有我們的同鄉'), ('leader', '喊話勸降'), ('soldier', '他們也这么喊我們'), ('leader', '那就看誰先把誰喊過來')],
 ],
 '白軍': [
  [('soldier', '紅軍在對岸喊話'), ('leader', '喊什麼'), ('soldier', '說有麵包'), ('leader', '我們有嗎'), ('soldier', '沒有'), ('leader', '那就別聽')],
  [('soldier', '騎兵連還沒回來'), ('leader', '等'), ('soldier', '等不到呢'), ('leader', '那就守住這個要點 等得到')],
 ],
}
for _k, _v in _ADD_FACTION_SCENES.items():
    FACTION_SCENES.setdefault(_k, []).extend(_v)

GRIM_SOLDIER += [
 '他把我的名字念錯了 我也沒力氣糾正','我剛才補了他一刀 他還在看我','地上那隻手不知道是誰的',
 '我們的連旗插在什麼地方 我已經記不清了','有人在喊集合 可是我們連名字都沒有了','這條戰壕我們來的時候是滿的',
 '我把他的信塞進去了 不知道能不能寄到','我開始習慣這個味道了 這才可怕','別再念名字了 念一個少一個',
 '後面的人在催 我們前面只剩幾個人','我昨天夢見回家了 醒來還是在這裡','下雨了 沖不掉這些東西',
 '我們守了一整夜 天亮了才發現周圍都沒人了','我不知道自己在朝誰開槍','他把剩下的水給了我 然後就沒再說話',
 '手榴彈的拉環我還留著 像個戒指','我們排只剩四個人 名字我都還記得','有人說戰爭快結束了 我已經不敢信',
 '我才剛學會他的名字','他一直在說對不起 我不知道他在跟誰說','營長說我們守住了 可是我們連陣地都快沒了',
 '我撿到了一張全家的照片 又放回去了','信裡說今年的麥子長得很好','我不想再記住新的名字了',
]
