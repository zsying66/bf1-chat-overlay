# -*- coding: utf-8 -*-
"""对话引擎 v6：bot 之间会互相接话，形成小剧场（含空爆梗）

- 单体事件（里程碑/排行榜/小队指令/重复被杀）照旧，按人设+语言+打字风格；
- 新增「场景」：一段 2~4 句的对白，按 1~2 秒间隔依次说出，看起来像实时对话；
- 场景有冷却，不会一直演；场景内的接话不走全局节流。
"""
import re, time

PLUGIN = {'name': 'smart_chat'}
RE_KILL = re.compile(r'native_kill shooter=(\d+) victim=(\d+)')
RE_BAY = re.compile(r'bayonet_native_effect index=(\d+).*killed=1')
RE_SQUAD = re.compile(r'alpha_squad_assignment team=(\d+) squad=(\d+) anchor=(\d+)')

# 场景对白（角色 A/B/C 依次取不同的 bot）
SCENES = [
    # 空爆梗
    [('A', '空爆不禁？'), ('B', '禁了'), ('C', '沒禁 隨便用'), ('A', '到底禁不禁')],
    [('A', '對面又在打空爆'), ('B', '禁了吧'), ('C', '檢舉了')],
    [('A', '空爆不禁？'), ('B', '禁了'), ('A', '我用的是迫擊炮'), ('B', '那也不許')],
    # 互怼
    [('A', '你剛才那槍打哪呢'), ('B', '打你臉上'), ('A', '有本事單挑')],
    [('A', '隊友別送了'), ('B', '你先管好你自己'), ('C', '別吵了，都在送')],
    [('A', '誰把坦克開走的'), ('B', '我借的'), ('A', '還我')],
    [('A', '你會不會玩'), ('B', '不會，你教我'), ('A', '菜就多練')],
    # 兵种
    [('A', '薩尼呢，救我'), ('B', '我是土雞'), ('C', '我也是')],
    [('A', '誰選的偵察'), ('B', '我，怎麼了'), ('A', '打不到人還佔坑')],
    [('A', '支援兵給彈藥'), ('B', '自己撿'), ('A', '沒彈了怎麼撿')],
    [('A', '土雞上啊，坦克在那'), ('B', '你先上'), ('A', '我沒反坦克雷')],
    # 载具
    [('A', '飛機墜了'), ('B', '我開的'), ('C', '看得出來')],
    [('A', '騎兵衝鋒'), ('B', '馬比人快'), ('A', '廢話')],
    [('A', '坦克衝點'), ('B', '坦克卡住了'), ('C', '又卡')],
    # 地图
    [('A', '凡爾登打成這樣'), ('B', '這圖就離譜'), ('A', '習慣了')],
    [('A', '亞眠火車站見'), ('B', '別去，那邊全是狙'), ('A', '那我繞後')],
    [('A', '阿貢森林太陰'), ('B', '樹裡全是人'), ('C', '別鑽樹')],
    [('A', '蘇瓦松這圖好大'), ('B', '跑死我了'), ('A', '有載具啊')],
    # 情绪/梗
    [('A', '誰在丟毒氣'), ('B', '戴面具'), ('A', '面具也沒用')],
    [('A', '這局又輸了'), ('B', '還有機會'), ('C', '機會早沒了')],
    [('A', '對面那個是掛吧'), ('B', '別亂說'), ('A', '你看他 KD')],
    [('A', '我剛復活又死'), ('B', '別衝那麼前'), ('A', '在家也被打死')],
    [('A', '這破網卡死了'), ('B', '我也是'), ('C', '服務器問題')],
    [('A', '打完這把睡了'), ('B', '才幾點'), ('A', '明早八點')],
    [('A', '這圖我熟，跟我走'), ('B', '上把你也這麼說'), ('A', '上把不算')],
]

# 单体台词按人设/语言（沿用）
PRO = {
 'arrogant': ['就這水平？', '我上我也行', '這也能叫 pro？'],
 'sarcastic': ['好耶，又一個送人頭的', '佩服佩服', '這波操作真精彩'],
 'kind': ['大佬帶帶我', '學到了', '打得好'],
 'chuuni': ['這就是強者的氣息', '凡人，見識一下吧', '黑暗在吞噬他'],
 'coward': ['別惹他，繞著走', '離他遠點', '先活下來再說'],
 'newbie': ['好厲害，怎麼做到的', '這遊戲怎麼玩', '我也想這麼強'],
 'meme': ['pro哥！', 'V震天！', '這人是不是開了'],
 'english': ['that guy is cracked', 'pro af', 'respect'],
 'silent': [],
 'boaster': ['我剛差點一打五', '上把我也這樣殺', '這算什麼，看我'],
 'gloomy': ['殺這麼多也贏不了', '反正最後還是輸', '沒用的'],
 'aggressive': ['沖就完事了！', '別慫，上！', '誰慫誰孫子'],
 'strategist': ['他位置太靠前，繞後', '先封煙再上', '別正面打，側翼'],
 'philosopher': ['殺戮沒有意義', '戰場上沒有贏家', '活著才最重要'],
 'joker': ['我剛把自己炸了', '這波穩了……開玩笑的', '哈哈哈我笑了'],
 'gambler': ['再來一把梭哈', '這波全壓', '運氣來了擋不住'],
 'streamer': ['兄弟們看我操作', '感謝老闆的禮物', '這波能上集錦'],
 'boomer': ['當年我們可不這麼打', '現在年輕人啊', '這遊戲變味了'],
 'contrarian': ['不一定吧', '你說的不對', '這也能吹？'],
 'troll': ['笑死', '就愛看這個', '這畫面太美了'],
 'lonewolf': ['別跟著我', '我一個人就行', '別來搶'],
 'jinx': ['這把穩了', '對面肯定輸', '不會出事的'],
}
RANK = {
 'arrogant': ['排行榜第一？也就那樣'], 'sarcastic': ['排行榜第一是 {n}，真了不起', '{n} 這局殺瘋了（諷刺）'],
 'kind': ['排行榜第一是 {n}，厲害'], 'chuuni': ['榜首 {n}，命運選中的人'], 'coward': ['第一是 {n}，別去惹他'],
 'newbie': ['{n} 是第一？好強'], 'meme': ['{n} 這局殺瘋了', '榜首 {n}，pro哥'], 'english': ['{n} is topping the board'],
 'silent': [], 'boaster': ['{n}？我有機會超過他'], 'gloomy': ['{n} 再強也帶不動'], 'aggressive': ['{n} 第一？我要乾他'],
 'strategist': ['重點盯 {n}'], 'philosopher': ['{n} 也只是數字'], 'joker': ['{n} 是不是吃了啥'],
 'gambler': ['押 {n} 贏'], 'streamer': ['家人們，榜首是 {n}'], 'boomer': ['{n} 這打法，我們那時候沒有'],
 'contrarian': ['{n} 也就運氣好'], 'troll': ['{n} 殺了這麼多，笑死'], 'lonewolf': ['別去搶 {n} 的人頭'],
 'jinx': ['{n} 這麼猛，肯定要被針對'],
}
ORDER = {
 'arrogant': ['跟著我，別拖後腿'], 'sarcastic': ['小隊目標更新了，希望有人跟'], 'kind': ['小隊目標更新，跟我走'],
 'chuuni': ['小隊目標已定，隨我來'], 'coward': ['目標更新了……大家小心'], 'newbie': ['目標更新了，我跟你們'],
 'meme': ['衝啊，為了目標'], 'english': ['new objective, push'], 'silent': [], 'boaster': ['看我的，跟我衝'],
 'gloomy': ['去了也守不住'], 'aggressive': ['直接衝，別磨嘰'], 'strategist': ['先佔側翼，再打點'],
 'philosopher': ['目標只是藉口，活著回來'], 'joker': ['目標更新，這次別炸隊友'], 'gambler': ['賭一把，直接上'],
 'streamer': ['家人們，跟我打這個點'], 'boomer': ['按老規矩，先守後攻'], 'contrarian': ['不一定非得打這個點'],
 'troll': ['這點丟了才好看'], 'lonewolf': ['我自己繞後，你們別管'], 'jinx': ['這個點穩了'],
}
AGAIN = {
 'arrogant': ['又是你？'], 'sarcastic': ['哇，又是你，真有緣'], 'kind': ['你沒事吧，別衝太前'],
 'chuuni': ['命運讓我們再次相遇'], 'coward': ['又是他……我先走'], 'newbie': ['怎麼又是他啊'],
 'meme': ['又是你，兄弟'], 'english': ['him again?'], 'silent': [], 'boaster': ['這次我不會再輸'],
 'gloomy': ['又來了，認命吧'], 'aggressive': ['再來，我不信'], 'strategist': ['他專打這條線，換路'],
 'philosopher': ['重複也是一種命運'], 'joker': ['又是我？劇本寫好了吧'], 'gambler': ['下把一定贏回來'],
 'streamer': ['家人們，他又來了'], 'boomer': ['這小子老盯著我'], 'contrarian': ['不一定是他強，是你走位差'],
 'troll': ['哈哈，又沒了'], 'lonewolf': ['我自己解決他'], 'jinx': ['別擔心，他不會再來了'],
}
LANG = {
 'en': {'PRO': ['pro af', 'that guy is cracked', 'goat'], 'RANK': ['{n} is topping the board'], 'ORDER': ['push the objective'], 'AGAIN': ['him again?']},
 'ru': {'PRO': ['это профи', 'красавчик'], 'RANK': ['{n} на первом месте'], 'ORDER': ['идём на точку'], 'AGAIN': ['опять он']},
 'ja': {'PRO': ['プロすぎる', 'うまい'], 'RANK': ['{n} がトップ'], 'ORDER': ['目標へ行こう'], 'AGAIN': ['またか']},
 'de': {'PRO': ['Pro!', 'stark gespielt'], 'RANK': ['{n} führt'], 'ORDER': ['zum Ziel'], 'AGAIN': ['schon wieder er']},
 'fr': {'PRO': ['quel pro', 'bien joué'], 'RANK': ['{n} en tête'], 'ORDER': ['on pousse'], 'AGAIN': ['encore lui']},
 'es': {'PRO': ['qué pro', 'bien jugado'], 'RANK': ['{n} lidera'], 'ORDER': ['vamos al objetivo'], 'AGAIN': ['otra vez él']},
 'ko': {'PRO': ['프로네', '잘한다'], 'RANK': ['{n} 1위'], 'ORDER': ['목표로 가자'], 'AGAIN': ['또 걔야']},
 'pt': {'PRO': ['que pro', 'muito bom'], 'RANK': ['{n} lidera'], 'ORDER': ['vamos ao objetivo'], 'AGAIN': ['ele de novo']},
 'it': {'PRO': ['che pro', 'bravo'], 'RANK': ['{n} in testa'], 'ORDER': ['andiamo al obiettivo'], 'AGAIN': ['di nuovo lui']},
 'tr': {'PRO': ['pro ya', 'helal'], 'RANK': ['{n} lider'], 'ORDER': ['hedefe gidelim'], 'AGAIN': ['yine o']},
 'pl': {'PRO': ['pro gracz', 'niezle'], 'RANK': ['{n} prowadzi'], 'ORDER': ['idziemy na cel'], 'AGAIN': ['znowu on']},
}

SP = {
 'COMPLAINT': ['隊友別送了','對面太準了','這圖太陰間','薩尼不救人','坦克又沒了','點又丟了','對面一堆狙','我沒彈了','這破網太卡','隊友在幹嘛','怎麼又是我','打不動了'],
 'EXCUSE':    ['我在繞後','我沒血','我剛復活','我卡了','我在等人','我這把沒槍','我在修坦克','我被壓制了'],
 'SNAP':      ['藉口真多','菜就多練','別找理由','行吧你贏了','說得跟真的一樣','我信你個鬼'],
 'OBSERVE':   ['對面在集結','左邊有腳步','坦克在後面','飛機過來了','有人繞後','對面退了','這個點能守','他們在打A','煙裡有人'],
 'REACT':     ['收到','跟我上','先別衝','撤一下','我來','掩護我','打不動','等一下'],
 'ORDER':     ['全隊下個點','壓上去','先封煙','守這個口子','別分散','繞後打','集火坦克'],
 'OBJECT':    ['不行','太遠了','沒彈藥','守著吧','我不同意','等一下先','別送'],
 'INSIST':    ['聽我的','走了','快點','不等了','跟上','別磨嘰'],
 'GRIPE':     ['這局要輸','沒人守點','對面人太多','隊友不配合','我盡力了'],
 'COMFORT':   ['還有機會','穩住','別急','慢慢打','能翻'],
 'SELF':      ['反正我也菜','我也一樣','別看我','我也送過','我也有責任'],
}

CROSS = [
 ('對面打得不錯', '運氣好而已'),
 ('你們坦克太猛了', '那是你們不修車'),
 ('別老躲後面', '你們狙也不出來'),
 ('這點讓你們了', '不用讓，我們自己拿'),
 ('你們薩尼不救人啊', '先救自己吧'),
 ('有種來B點', '馬上到'),
 ('對面那個狙很煩', '換個位置再來'),
 ('GG，下把繼續', '別跑'),
]

SCENE_TPL = [
    [('A','COMPLAINT'),('B','EXCUSE'),('C','SNAP')],
    [('A','OBSERVE'),('B','REACT')],
    [('A','ORDER'),('B','OBJECT'),('A','INSIST')],
    [('A','GRIPE'),('B','COMFORT'),('C','SELF')],
]

_state = {'kills': {}, 'last_emit': 0.0, 'mentioned': {}, 'last_rank': 0.0, 'deaths': {},
          'pending': [], 'last_scene': 0.0}

def _name(ctx, idx): return ctx.name_of(idx)
def _can_emit(secs=8.0):
    now = time.time()
    if now - _state['last_emit'] < secs: return False
    _state['last_emit'] = now; return True

def _pool(ctx, idx, event):
    lang = ctx.lang(idx)
    if lang == 'zh':
        p = ctx.personality(idx)
        base = {'PRO': PRO, 'RANK': RANK, 'ORDER': ORDER, 'AGAIN': AGAIN}[event]
        return base.get(p) or []
    return (LANG.get(lang) or LANG['en'])[event]

def _emit_text(ctx, idx, text, chan='team'):
    ctx.say(_name(ctx, idx), ctx.transform(idx, text), chan)

def _speak(ctx, idx, event, chan='team', chance=0.5):
    pool = _pool(ctx, idx, event)
    if not pool or ctx.rnd.random() > chance: return False
    text = ctx.rnd.choice(pool)
    if '{n}' in text: return False
    _emit_text(ctx, idx, text, chan)
    return True



def _defend_line(ctx):
    side = ctx.cfg.get('_side')
    if side == 'atk':
        return ctx.pick(SP['ATTACK'])
    if side == 'def':
        return ctx.pick(SP['DEFEND'])
    flags = ctx.cfg.get('_flags') or []
    ours = flags.count(1); theirs = flags.count(2)
    if ours >= theirs:
        return ctx.pick(SP['DEFEND'])
    return ctx.pick(SP['ATTACK'])


def _flag_line(ctx):
    """不直接报归属，用"偷点/守点"之类的玩家口吻"""
    flags = ctx.cfg.get('_flags')
    if not flags or len(flags) < 6:
        return ctx.pick(SP['FLAG'])
    i = ctx.rnd.randrange(6)
    L = 'ABCDEF'[i]
    own = flags[i]
    if own == 1:
        pool = ['對面在偷 %s' % L, '%s 沒人守？' % L, '回 %s 看一下' % L, '有人去 %s 嗎' % L]
    elif own == 2:
        pool = ['%s 被偷了' % L, '對面拿下 %s 了' % L, '去搶 %s' % L, ' %s 有人在偷' % L]
    else:
        pool = ['%s 沒人管' % L, '去拿 %s' % L, '有人在偷 %s' % L, '%s 偷一下' % L]
    return ctx.pick(pool)

def _cat_line(ctx, cat):
    if cat == 'FLAG':
        return _flag_line(ctx)
    if cat == 'DEFEND':
        return _defend_line(ctx)
    if cat == 'MAPG':
        m = ctx.cfg.get('_map')
        if m in MAP_SPECIFIC and ctx.rnd.random() < 0.8:
            return ctx.rnd.choice(MAP_SPECIFIC[m])
    if cat in ('TANK', 'TANKFOCUS', 'BEHEMOTH', 'VEHICLE', 'TANKCREW', 'PILOT', 'ANTIAIR', 'CREW', 'SYNERGY') and ctx.cfg.get('_map') in NO_VEHICLE_MAPS:
        return ctx.pick(['這圖沒車','不會有車','沒車，靠腿','跑圖吧'])
    if cat in ('ORDER','ATTACK','DEFEND','FLAG','OBSERVE','TANKCREW','PILOT','SYNERGY','MEDIC','SUPPORT','SCOUT','ASSAULT') and ctx.rnd.random() < 0.45:
        return _gen_call(ctx)
    base = ctx.pick(SP[cat])
    if base[-1] not in '！啊。…':
        base += ctx.rnd.choice(EMPH)
    if ctx.rnd.random() < 0.12:
        base += ' ' + ctx.rnd.choice(SP[cat])
    return base

def _start_scene(ctx):
    if not _state.get('dbg_teams'):
        _state['dbg_teams'] = True
        try:
            import os
            teams = getattr(ctx.app, 'teams', {})
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            with open(os.path.join(root, 'overlay.log'), 'a', encoding='utf-8') as f:
                f.write('[teams debug] count=%d sample=%r human=%r\n' % (len(teams), list(teams.items())[:6], ctx.human_team))
        except Exception:
            pass
    now = time.time()
    if now - _state['last_scene'] < 15: return
    if ctx.rnd.random() > 0.6: return
    _state['last_scene'] = now
    r0 = ctx.rnd.random()
    if r0 < 0.22:
        langs = [l for l in LANG_SCENES if l != 'zh']
        lang = ctx.rnd.choice(langs)
        ids_l = [i for i in (ctx.app.name_map.keys()) if ctx.lang(i) == lang]
        if len(ids_l) >= 2:
            cast = ctx.rnd.sample(ids_l, min(3, len(ids_l)))
            scene = ctx.rnd.choice(LANG_SCENES[lang])
            role = {}
            for i2, ch in enumerate('ABCDE'):
                role[ch] = cast[i2] if i2 < len(cast) else cast[i2 % len(cast)]
            delay = 0.0
            for (rr, text) in scene:
                _state['pending'].append({'due': now + delay, 'idx': role[rr], 'text': text, 'chan': 'team'})
                delay += 1.2 + ctx.rnd.random() * 1.0
            return
    r = ctx.rnd.random()
    flags_now = ctx.cfg.get('_flags')
    if flags_now and len(flags_now) >= 3 and ctx.rnd.random() < 0.3:
        tpl = ctx.rnd.choice([[('A','FLAG'),('B','DEFEND'),('C','REACT')],
                              [('A','FLAG'),('B','ATTACK'),('A','URGENT')],
                              [('A','DEFEND'),('B','FLAG'),('C','DEFEND')]])
        scene = [(role, _cat_line(ctx, cat)) for role, cat in tpl]
        ids = [i for i in (ctx.app.name_map.keys()) if ctx.lang(i) == 'zh'] or list(ctx.app.name_map.keys()) or [0]
        cast = ctx.rnd.sample(ids, min(3, len(ids)))
        if len(cast) < 2:
            return
        role = {}
        for i2, ch in enumerate('ABCDE'):
            role[ch] = cast[i2] if i2 < len(cast) else cast[i2 % len(cast)]
        delay = 0.0
        for (rr, text) in scene:
            _state['pending'].append({'due': now + delay, 'idx': role[rr], 'text': text, 'chan': 'team'})
            delay += 1.0 + ctx.rnd.random() * 1.0
        return
    if r < 0.20:
        tpl = ctx.rnd.choice(LIFE_TPL)
        scene = [(role, ctx.rnd.choice(LIFE[cat])) for role, cat in tpl]
    elif r < 0.45:
        ids2 = [i for i in (ctx.app.name_map.keys()) if ctx.lang(i) == 'zh'] or list(ctx.app.name_map.keys()) or [0]
        ht = ctx.human_team
        if ht not in (1, 2):
            teams = [ctx.team_of(i) for i in ids2]
            nz = [x for x in teams if x in (1, 2)]
            ht = nz[0] if nz else 0
        mine = [i for i in ids2 if ctx.team_of(i) == ht]
        foe = [i for i in ids2 if ctx.team_of(i) not in (0, ht)]
        if mine and foe:
            a = ctx.rnd.choice(mine); b = ctx.rnd.choice(foe)
            line_a, line_b = ctx.rnd.choice(CROSS + CROSS_MORE)
            _state['pending'].append({'due': now, 'idx': a, 'text': line_a, 'chan': 'all'})
            _state['pending'].append({'due': now + 1.5 + ctx.rnd.random(), 'idx': b, 'text': line_b, 'chan': 'all'})
            return
        tpl = ctx.rnd.choice(SCENE_TPL)
        scene = [(role, _cat_line(ctx, cat)) for role, cat in tpl]
    elif ctx.rnd.random() < 0.65:
        tpl = ctx.rnd.choice(SCENE_TPL)
        scene = [(role, _cat_line(ctx, cat)) for role, cat in tpl]
    else:
        _curmap = ctx.cfg.get('force_map') or ctx.cfg.get('_map') or ''
    _alias = [('阿爾貢森林', '阿爾貢', '阿貢森林', '阿貢'), ('凡爾登高地', '凡爾登'), ('蒙特格拉帕', '格拉巴山'), ('亞眠',), ('蘇瓦松',)]
    def _scene_ok(sc):
        txt = ''.join(x[1] for x in sc)
        for g in _alias:
            if any(a in txt for a in g) and not any(a in _curmap for a in g):
                return False
        return True
    _pool = [s for s in SCENES if _scene_ok(s)] or SCENES
    scene = ctx.rnd.choice(_pool)
    ids = [i for i in (ctx.app.name_map.keys()) if ctx.lang(i) == 'zh'] or list(ctx.app.name_map.keys()) or [0]
    if ctx.rnd.random() < 0.3:
        ht = ctx.human_team or 0
        mine = [i for i in ids if ctx.team_of(i) == ht]
        foe = [i for i in ids if ctx.team_of(i) not in (0, ht)]
        if mine and foe:
            a = ctx.rnd.choice(mine); b = ctx.rnd.choice(foe)
            line_a, line_b = ctx.rnd.choice(CROSS)
            _state['pending'].append({'due': now, 'idx': a, 'text': line_a, 'chan': 'all'})
            _state['pending'].append({'due': now + 1.5 + ctx.rnd.random(), 'idx': b, 'text': line_b, 'chan': 'all'})
            return
    want = ctx.rnd.choice([2, 2, 3, 3, 4, 5])
    cast = ctx.rnd.sample(ids, min(want, len(ids)))
    if len(cast) < 2: return
    role = {}
    for i, ch in enumerate('ABCDE'):
        role[ch] = cast[i] if i < len(cast) else cast[i % len(cast)]
    delay = 0.0
    for (r, text) in scene:
        idx = role[r]
        chan = 'all' if ctx.rnd.random() < 0.25 else 'team'
        _state['pending'].append({'due': now + delay, 'idx': idx, 'text': text, 'chan': chan})
        delay += 1.0 + ctx.rnd.random() * 1.2

def _on_kill(ctx, shooter, victim):
    n = _state['kills'].get(shooter, 0) + 1
    _state['kills'][shooter] = n
    _state['deaths'][victim] = _state['deaths'].get(victim, 0) + 1
    if n in (5, 10, 15, 20, 25, 30):
        key = (shooter, n); now = time.time()
        if now - _state['mentioned'].get(key, 0) > 60 and _can_emit():
            _state['mentioned'][key] = now
            if ctx.rnd.random() < 0.5:
                idx = ctx.rnd.choice(list(ctx.app.name_map.keys()) or [0])
                _speak(ctx, idx, 'PRO', 'all' if ctx.rnd.random() < 0.35 else 'team', 0.8)
    if _state['deaths'].get(victim, 0) == 2 and _can_emit():
        if ctx.rnd.random() < 0.25:
            _speak(ctx, victim, 'AGAIN', 'team', 1.0)
    # 偶尔来一段小剧场
    _start_scene(ctx)

def _maybe_rank(ctx):
    now = time.time()
    if now - _state['last_rank'] < 90: return
    _state['last_rank'] = now
    kills = _state['kills']
    if not kills: return
    top = max(kills, key=lambda k: kills[k])
    if kills[top] < 5: return
    if _can_emit():
        idx = ctx.rnd.choice(list(ctx.app.name_map.keys()) or [0])
        pool = _pool(ctx, idx, 'RANK')
        if not pool: return
        text = ctx.rnd.choice(pool).format(n=_name(ctx, top))
        ctx.say(_name(ctx, idx), ctx.transform(idx, text), 'team')

def on_tick(ctx):
    if ctx.cfg.get('war_mode', True):
        return
    if ctx.cfg.get('_war'):
        return
    if not ctx.cfg.get('_in_match', True):
        return
    tk = ctx.cfg.get('_battalion_tickets')
    if isinstance(tk, int) and 0 < tk <= 25 and now - _state.get('hype', 0) > 9 and ctx.rnd.random() < 0.35:
        _state['hype'] = now
        ids = list(ctx.app.name_map.keys()) or [0]
        i = ctx.rnd.choice(ids)
        ctx.say(ctx.name_of(i), ctx.pick(HYPE), 'team')
    now = time.time()
    for item in list(_state['pending']):
        if now >= item['due']:
            _emit_text(ctx, item['idx'], item['text'], item['chan'])
            _state['pending'].remove(item)
    for line in ctx.log_lines():
        m = RE_KILL.search(line)
        if m:
            _on_kill(ctx, int(m.group(1)), int(m.group(2))); continue
        m = RE_BAY.search(line)
        if m:
            _on_kill(ctx, int(m.group(1)), int(m.group(1))); continue
        m = RE_SQUAD.search(line)
        if m:
            team, squad = int(m.group(1)), int(m.group(2))
            if ctx.in_squad and (team, squad) == (ctx.human_team, ctx.human_squad) and _can_emit():
                if ctx.rnd.random() < 0.5:
                    idx = ctx.rnd.choice(list(ctx.app.name_map.keys()) or [0])
                    _speak(ctx, idx, 'ORDER', 'squad', 1.0)
    if now - _state['last_scene'] > 18 and ctx.rnd.random() < 0.55:
        _start_scene(ctx)
    _maybe_rank(ctx)

SP['COMPLAINT'] += ['誰踩的雷','又沒人補位','對面手雷真多','這坡上不去','隊友不跟','我被夾了']
SP['EXCUSE'] += ['我在點外','我沒子彈','我在找路','我卡牆角']
SP['SNAP'] += ['行行行','你開心就好','說完了嗎','就這']
SP['OBSERVE'] += ['點被佔了','他們在D','橋上有坦克','有人架機槍','對面在繞山','A點空了']
SP['REACT'] += ['掩護','我堵口','別過來','等我']
SP['ORDER'] += ['點集合','先拿C','守住橋','封路口']
SP['OBJECT'] += ['來不及','太遠','我不去','守家']
SP['INSIST'] += ['必須去','現在','別廢話','聽我']
SP['GRIPE'] += ['又被偷點','這局懸','沒人補位','對面太齊']
SP['COMFORT'] += ['別慌','有救','再來一次','頂住']
SP['SELF'] += ['我也送','我菜','別學我','我的錯']
SCENE_TPL += [
    [('A','OBSERVE'),('B','OBJECT'),('C','REACT')],
    [('A','ORDER'),('B','REACT'),('C','SNAP')],
    [('A','COMPLAINT'),('B','COMFORT'),('A','SELF')],
]

SCENE_TPL += [
    [('A','COMPLAINT'),('B','EXCUSE'),('C','SNAP'),('B','SELF'),('A','COMFORT')],
    [('A','OBSERVE'),('B','REACT'),('C','OBJECT'),('A','ORDER'),('D','INSIST')],
    [('A','ORDER'),('B','OBJECT'),('C','OBJECT'),('A','INSIST'),('D','REACT')],
    [('A','GRIPE'),('B','COMFORT'),('C','GRIPE'),('D','INSIST'),('A','SELF')],
    [('A','OBSERVE'),('B','REACT'),('C','OBSERVE'),('D','REACT'),('E','SNAP')],
]

# ---- 生活化话题 ----
LIFE = {
 'food': ['等下吃什麼', '餓了', '打完這把去煮麵', '有人吃過那家新開的嗎', '我冰箱只剩蛋'],
 'sleep': ['打完這把睡了', '睏', '明天還要上班', '再一局就下', '昨晚三點才睡'],
 'work': ['上班摸魚中', '明天開會煩死', '老闆又加活', '這週末還要加班', '辭職算了'],
 'weather': ['外面在下雨', '今天好熱', '空調壞了', '降溫了記得加衣'],
 'music': ['這歌好聽', '耳機沒電了', '有人聽金屬嗎', '背景音樂挺帶感'],
 'pet': ['貓又踩我鍵盤', '狗在叫', '我家貓在旁邊看', '養貓的舉手'],
 'misc': ['手機快沒電', '快遞到了', '剛泡了杯茶', '椅子太硬了', '眼睛好酸'],
}
LIFE_TPL = [
    [('A','food'),('B','misc')],
    [('A','sleep'),('B','sleep')],
    [('A','work'),('B','work')],
    [('A','weather'),('C','misc')],
    [('A','pet'),('B','misc'),('A','food')],
]
CROSS_MORE = [
 ('你們那邊有活人嗎', '有，都在等你'),
 ('對面別一直蹲了', '我們這叫戰術'),
 ('你們薩尼是擺設？', '先救自己吧'),
 ('打得挺兇啊', '還沒熱身'),
 ('這局你們穩了', '別立flag'),
 ('你們坦克呢', '被你們炸了'),
 ('有沒有隊友啊', '有，只是不在這'),
 ('你們是不是機器人', '你猜'),
]

LIFE.update({
 'tv':     ['在追劇', '這部爛尾了', '電影院太貴', '有人看球嗎', 'Netflix 又漲價'],
 'sports': ['昨晚那場看了嗎', '這球太離譜', '主隊又輸', '週末有比賽'],
 'net':    ['熱搜看了嗎', '這梗過時了', '群裡在傳', '又上熱搜了', '刷到一個離譜視頻'],
 'tech':   ['顯卡又漲了', '電腦卡成PPT', '想換滑鼠', '散熱不行了', 'WiFi 又斷'],
 'travel': ['想出去走走', '機票太貴', '下個月請假', '海邊風大', '想爬山'],
 'drink':  ['來杯咖啡', '喝了三罐', '奶茶續命', '今晚不喝了', '酒量不行了'],
 'roomie': ['室友又在打遊戲', '樓上裝修', '快遞堆門口', '房租又漲'],
})
LIFE_TPL += [
    [('A','tv'),('B','net')],
    [('A','sports'),('C','drink')],
    [('A','tech'),('B','tech')],
    [('A','travel'),('B','roomie'),('A','drink')],
    [('A','net'),('B','tv'),('C','sports')],
]

SP['TANK'] = ['有人看到車嗎','車呢','對面有車嗎','注意有沒有車']
SP['TANKFOCUS'] = ['有車就打','車在哪','注意裝甲']
SP['BEHEMOTH'] = ['巨獸呢','這局有巨獸嗎']
SP['VEHICLE'] = ['有車嗎','車呢','誰開車']
SP.update({
 'SCOUT':   ['偵察別窩後面打狙了','偵察往前挪','偵察去點裡看看','別一直趴著','偵察給個閃光','狙別只會蹲'],
 'MEDIC':   ['薩尼跟上','醫療別只顧自己','醫療救人啊','醫療在前面幹嘛','醫療包丟一下'],
 'SUPPORT': ['支援給彈藥','支援架機槍壓住','支援別躲了','支援封個煙'],
 'ASSAULT': ['突擊衝點','突擊去炸坦克','突擊別怕死','突擊先上'],
 'TANK':    ['坦克往前壓','坦克別卡家裡','坦克掩護步兵','坦克退什麼'],
 'FLAG':    ['點要丟了','快去下個點','守這個點','別擠一個點','分一個人去後點'],
 'SPOT':    ['給個標記','標一下坦克','偵察標記啊','誰標的點'],
})
SCENE_TPL += [
    [('A','SCOUT'),('B','SPOT'),('C','SCOUT')],
    [('A','MEDIC'),('B','MEDIC'),('A','FLAG')],
    [('A','SUPPORT'),('B','TANK'),('C','ASSAULT')],
    [('A','FLAG'),('B','FLAG'),('C','SCOUT')],
    [('A','ASSAULT'),('B','TANK'),('A','SPOT')],
]

SP['TANK'] = ['有人看到車嗎','車呢','對面有車嗎','注意有沒有車']
SP['TANKFOCUS'] = ['有車就打','車在哪','注意裝甲']
SP['BEHEMOTH'] = ['巨獸呢','這局有巨獸嗎']
SP['VEHICLE'] = ['有車嗎','車呢','誰開車']
SP.update({
 'FLARE':   ['打信號彈！！！','偵察打信號彈','信號彈呢！！！','閃光彈丟一個','誰有信號彈'],
 'SMOKE':   ['封煙！！！','快封煙','煙呢！！！','誰封的煙','封煙救人'],
 'MEDSMOKE':['薩尼封煙救人','醫療封煙拉人','醫療別站煙外','醫療煙裡拉人'],
 'TANKFOCUS':['集火坦克！！！','打坦克側面','集火巨獸','巨獸來了！！！','先打巨獸','坦克別硬頂'],
 'URGENT':  ['快！！！','現在！！！','別愣了！！！','馬上！！！'],
})
SCENE_TPL += [
    [('A','FLARE'),('B','REACT'),('C','SMOKE')],
    [('A','SMOKE'),('B','MEDSMOKE'),('A','URGENT')],
    [('A','TANKFOCUS'),('B','TANKFOCUS'),('C','URGENT')],
    [('A','FLARE'),('B','URGENT'),('C','REACT')],
    [('A','MEDSMOKE'),('B','REACT'),('C','SMOKE')],
]

SP['TANK'] = ['有人看到車嗎','車呢','對面有車嗎','注意有沒有車']
SP['TANKFOCUS'] = ['有車就打','車在哪','注意裝甲']
SP['BEHEMOTH'] = ['巨獸呢','這局有巨獸嗎']
SP['VEHICLE'] = ['有車嗎','車呢','誰開車']
SP.update({
 'GRENADE': ['手榴彈！！！','扔雷','集束手雷','破片手雷','毒氣彈','燃燒彈','別站一起'],
 'SMOKEG': ['煙霧彈','封煙！！！','煙呢','煙裡救人','打煙過點'],
 'AT':      ['反坦克手雷','炸坦克','打側面','集束手雷炸車','反坦克砲上','坦克沒人管？'],
 'MEDICG':  ['醫療包','繃帶','針筒呢','救人！！！','薩尼封煙救人'],
 'AMMOG':   ['彈藥包','彈藥箱','補彈','支援給彈','沒子彈了！！！'],
 'SPOTG':   ['信號彈','標記那個','偵察打信號','閃光信號','標坦克'],
 'MORTAR':  ['迫擊砲','砲擊','炸點','沒人打砲？'],
 'LIMPET':  ['黏性炸藥','炸橋','爆破','貼上去炸'],
 'BAYONET': ['上刺刀','衝鋒！！！','刺刀衝'],
 'MELEE':   ['近戰','刀他','鏟子','別跑了'],
 'BEHEMOTH':['巨獸！！！','裝甲列車','飛艇','戰艦','先打巨獸'],
 'ELITE':   ['精英兵','火焰兵','重裝','哨兵','機槍兵'],
 'VEHICLE': ['修車','上車','坦克掩護','騎兵衝'],
 'SLANG':   ['送人頭','拉槍線','包抄','繞後','架槍','蹲點','補位','報點','被壓制了'],
})
SCENE_TPL += [
    [('A','GRENADE'),('B','SMOKEG'),('C','URGENT')],
    [('A','AT'),('B','TANKFOCUS'),('A','URGENT')],
    [('A','MEDICG'),('B','SMOKEG'),('C','MEDSMOKE')],
    [('A','AMMOG'),('B','REACT'),('C','SLANG')],
    [('A','SPOTG'),('B','SPOTG'),('C','REACT')],
    [('A','BEHEMOTH'),('B','AT'),('C','URGENT')],
    [('A','SLANG'),('B','SLANG'),('C','SLANG')],
]

SP['TANK'] = ['有人看到車嗎','車呢','對面有車嗎','注意有沒有車']
SP['TANKFOCUS'] = ['有車就打','車在哪','注意裝甲']
SP['BEHEMOTH'] = ['巨獸呢','這局有巨獸嗎']
SP['VEHICLE'] = ['有車嗎','車呢','誰開車']
SP.update({
 'MAPG': ['這圖太開闊','巷戰別擠','這圖有狙位','載具圖','過橋小心','別在空地跑','這圖我熟','繞側翼','山頭有狙'],
 'SLANG2': ['離譜','逆天','白給','破防了','樂','笑死','急了','擺爛','心態沒了','就這','經典','寄','涼涼','666','牛逼','草','血壓上來了','人體描邊','陰間'],
})
SCENE_TPL += [
    [('A','MAPG'),('B','SLANG2'),('C','MAPG')],
    [('A','SLANG2'),('B','SLANG2'),('C','SLANG2')],
    [('A','MAPG'),('B','SLANG2')],
]

MAP_SPECIFIC = {
 '亞眠': ['巷戰小心二樓','別走中間大街','橋頭有人','繞後面的巷子'],
 '阿爾貢森林': ['林子裡有人','別擠小路','樹後有狙','山脊別走'],
 '蘇瓦松': ['麥田別跑','石頭後面有人','鎮子裡打巷戰'],
 '凡爾登高地': ['山坡別停留','打煙過點','坑道口有埋伏','別站高地'],
 '法奧堡壘': ['隧道有人','別擠門口','堡壘裡面打'],
 '西奈沙漠': ['沙丘有狙','注意載具','別在空地跑'],
 '蒙特格拉帕': ['山上視野好','別繞纜車','石頭後面'],
 '聖康坦疤痕': ['戰壕有人','別走中間','村口有機槍'],
 '尼維爾之夜': ['天黑別亂跑','打信號彈','照明彈呢'],
 '加利西亞': ['平原太開闊','找掩體','別站大路'],
 '沃爾加河畔': ['河邊有狙','過橋小心','山上有人'],
 '察里津': ['巷子裡有人','別擠樓梯','二樓藏人'],
 '阿爾比恩': ['海邊有船','島中間打','小心背後'],
 '赫爾戈蘭灣': ['海上載具','島上有狙','港口別停'],
 '索姆河': ['泥地跑不動','壕溝裡有人','別站開闊'],
 '帕斯尚爾': ['泥濘慢','村莊廢墟有人','打煙'],
 '卡波雷托': ['山道窄','橋頭有人','別爬山'],
}

# 批量扩充
EXTRA = {
 'COMPLAINT': ['又沒人補位','這也能被偷','隊友在打什麼','我視野全黑'],
 'EXCUSE': ['我在換彈','我剛復活','我在救人','我被煙擋了'],
 'SNAP': ['行','你說得對','呵呵','隨你','別說了'],
 'OBSERVE': ['右邊有人','後面有腳步','有人在樓上','坦克在退','對面沒人守','小心地雷'],
 'REACT': ['我來','掩護','等我一下','別急'],
 'ORDER': ['分頭','守樓梯','封口子','壓過去'],
 'OBJECT': ['太危險','沒煙不去','等我補彈','先別'],
 'INSIST': ['執行','現在就上','別囉嗦','聽我的'],
 'GRIPE': ['又被偷','沒人管','我盡力了','這隊沒救'],
 'COMFORT': ['還有時間','別慌','頂住','再來'],
 'SELF': ['我的','怪我','我也菜','別學我'],
 'SCOUT': ['偵察往前','狙支援一下','別在那邊趴','偵察去標點'],
 'MEDIC': ['醫療跟上','醫療拉人','醫療包丟','醫療別衝'],
 'SUPPORT': ['支援彈藥','支援壓制','支援架槍','支援封煙'],
 'ASSAULT': ['突擊上','突擊炸車','突擊衝','突擊別慫'],
 'TANK': ['坦克壓上','坦克退後','坦克掩護','坦克別停'],
 'FLAG': ['點空了','回點','守點','去下個點'],
 'SPOT': ['標一下','標坦克','標人','偵察標記'],
 'GRENADE': ['扔雷！！！','手雷呢','別站一起','集束','毒氣'],
 'SMOKEG': ['封煙！！！','煙呢','煙丟哪','打煙'],
 'AT': ['炸坦克','打側面','反坦克手雷','沒人管坦克？'],
 'MEDICG': ['醫療包','救人','繃帶','針筒'],
 'AMMOG': ['補彈','彈藥包','沒子彈','支援給彈'],
 'SPOTG': ['信號彈','標記','偵察標','閃光'],
 'MORTAR': ['迫擊砲','砲擊','炸點','支援砲'],
 'LIMPET': ['炸橋','貼炸彈','爆破','黏性炸藥'],
 'BAYONET': ['上刺刀','衝！','刺刀'],
 'MELEE': ['刀他','鏟子','近戰'],
 'BEHEMOTH': ['巨獸！！！','打巨獸','列車','飛艇','先打巨獸'],
 'ELITE': ['火焰兵','重裝','哨兵','精英'],
 'VEHICLE': ['修車','上車','騎兵','掩護坦克'],
 'SLANG': ['送','白給','離譜','急了','破防','擺爛','寄','心態'],
 'MAPG': ['這圖大','巷戰','載具圖','山頭有狙','過橋小心','別跑空地'],
 'SLANG2': ['離譜','逆天','白給','破防了','樂','笑死','急了','擺爛','心態沒了','就這','經典','寄','涼涼','666','牛逼','草'],
}
for _k, _v in EXTRA.items():
    if _k in SP:
        SP[_k] = list(dict.fromkeys(SP[_k] + _v))
MAP_SPECIFIC.update({
 '亞眠': ['巷戰小心二樓','別走中間大街','橋頭有人','繞後面巷子','廣場有狙','別從正面過'],
 '阿爾貢森林': ['林子裡有人','別擠小路','樹後有狙','山脊別走','林間有人','小心地雷'],
 '凡爾登高地': ['山坡別停留','打煙過點','坑道口有埋伏','別站高地','石頭後面'],
 '西奈沙漠': ['沙丘有狙','注意載具','別在空地跑','F點遠','村裡有人'],
 '蒙特格拉帕': ['山上視野好','別繞纜車','石頭後面','教堂有人'],
 '察里津': ['巷子裡有人','別擠樓梯','二樓藏人','廣場有狙'],
 '赫爾戈蘭灣': ['海上載具','島上有狙','港口別停','水面有人'],
 '索姆河': ['泥地跑不動','壕溝裡有人','別站開闊','村莊有伏'],
 '帕斯尚爾': ['泥濘慢','村莊廢墟有人','打煙','土坡有機槍'],
 '卡波雷托': ['山道窄','橋頭有人','別爬山','溪谷有人'],
})
CROSS_MORE.extend([
 ('你們狙呢', '在你們頭上'),
 ('別躲了，出來打', '你先出來'),
 ('這點你們不要了？', '送你了'),
 ('對面有人嗎', '有，很多'),
 ('你們坦克呢', '被你們炸了'),
])

MAP_SPECIFIC.update({
 '阿奇巴巴': ['山頭有狙','壕溝有人','別衝正面','沙丘小心'],
 '布魯姆': ['橋頭有人','河邊有狙','別擠橋'],
 '河口': ['水面有船','岸邊有人','別站空地'],
 '聖康坦疤痕': ['戰壕有人','別走中間','村口有機槍','麥田有狙'],
})

SP['TANK'] = ['有人看到車嗎','車呢','對面有車嗎','注意有沒有車']
SP['TANKFOCUS'] = ['有車就打','車在哪','注意裝甲']
SP['BEHEMOTH'] = ['巨獸呢','這局有巨獸嗎']
SP['VEHICLE'] = ['有車嗎','車呢','誰開車']
SP.update({
 'DEFEND': ['守點！','守住這個口','別退','頂住','頂住','別讓對面過','回防'],
 'ATTACK': ['壓上去','衝點','衝點','拿下這個點','推進去','別停'],
})
SCENE_TPL += [
    [('A','FLAG'),('B','DEFEND'),('C','REACT')],
    [('A','FLAG'),('B','ATTACK'),('A','URGENT')],
    [('A','DEFEND'),('B','DEFEND'),('C','FLAG')],
]

# 运行时变体扩展：基础喊话 + 强调后缀 + 组合
EMPH = ['', '', '！', '！！！', '啊', '快']
MORE_BASE = {
 'FLARE': ['信號彈','打信號彈','偵察信號','閃光信號','照明彈','標記一下'],
 'SMOKE': ['封煙','煙霧彈','打煙','丟煙','煙呢','煙掩護'],
 'MEDSMOKE': ['醫療封煙','醫療拉人','薩尼救人','醫療跟上','醫療在幹嘛'],
 'TANKFOCUS': ['集火坦克','打裝甲','巨獸集火','打側面','先打巨獸','炸車'],
 'GRENADE': ['手雷','扔雷','破片','毒氣彈','燃燒彈','集束手雷'],
 'AT': ['反坦克','炸坦克','火箭砲','側面','反坦克手雷'],
 'MEDICG': ['醫療包','繃帶','針筒','救人','醫療呢'],
 'AMMOG': ['彈藥','補彈','彈藥箱','彈藥包','沒子彈'],
 'SPOTG': ['標記','標坦克','標人','閃光','信號彈'],
 'MORTAR': ['迫擊砲','砲擊','炸點','支援砲'],
 'LIMPET': ['黏性炸藥','爆破','炸橋','貼炸藥'],
 'BAYONET': ['上刺刀','衝鋒','刺刀'],
 'MELEE': ['刀他','鏟子','近戰','貼臉'],
 'BEHEMOTH': ['巨獸','裝甲列車','飛艇','戰艦','打巨獸'],
 'ELITE': ['火焰兵','重裝','哨兵','精英','機槍兵'],
 'VEHICLE': ['修車','上車','坦克掩護','騎兵','車呢'],
 'SLANG': ['離譜','白給','急了','破防','擺爛','寄','心態','送'],
 'MAPG': ['這圖大','巷戰','載具圖','山頭有狙','過橋小心','別跑空地'],
 'DEFEND': ['守','守點','別退','頂住','回防','守口子','別過'],
 'ATTACK': ['衝','壓上','推','拿點','別停','衝點'],
 'FLAG': ['點','偷點','回點','守點'],
}
for _k, _v in MORE_BASE.items():
    if _k in SP:
        SP[_k] = list(dict.fromkeys(SP[_k] + _v))

SCENE_TPL += [
    [('A','COMPLAINT'),('B','SNAP'),('C','COMFORT'),('A','SELF')],
    [('A','OBSERVE'),('B','ORDER'),('C','REACT'),('A','SLANG')],
    [('A','SLANG'),('B','SNAP'),('A','GRIPE')],
    [('A','ORDER'),('B','ATTACK'),('C','ATTACK'),('A','URGENT')],
    [('A','DEFEND'),('B','DEFEND'),('C','SLANG2')],
    [('A','MEDIC'),('B','MEDSMOKE'),('C','SMOKE'),('A','REACT')],
    [('A','SCOUT'),('B','SPOTG'),('C','SCOUT')],
    [('A','TANK'),('B','AT'),('C','TANKFOCUS'),('A','URGENT')],
    [('A','MAPG'),('B','OBSERVE'),('C','SLANG2')],
]

LANG_MORE = {
 'en': ['push the point','watch left','need a medic','enemy tank','smoke first','hold here','fall back','good fight','my fault','quiet... too quiet','one more wave','ammo low'],
 'ru': ['на точку','слева враг','нужен медик','танк там','дым','держим','отход','хороший бой','моя вина','тихо'],
 'ja': ['点に行く','左に敵','医療兵必要','タンク','煙を張る','守れ','下がる','いい試合','すまん','静かすぎる'],
 'de': ['zum Punkt','links Feind','Sanitäter!','Panzer','Rauch','halten','zurück','gutes Spiel','mein Fehler','zu ruhig'],
 'fr': ['au point','gauche','médic','char','fumée','tenir','reculer','beau combat','ma faute'],
 'es': ['al punto','izquierda','médico','tanque','humo','aguantar','retirada','buen combate'],
 'pt': ['no ponto','esquerda','médico','tanque','fumaça','segurar','recuar','boa luta'],
 'it': ['al punto','sinistra','medico','carro','fumo','tenere','indietro','bella partita'],
 'tr': ['noktaya','solda','doktor','tank','duman','tut','geri','iyi oyun'],
 'pl': ['na punkt','lewa','medyk','czołg','dym','trzymać','wycofać','dobra gra'],
}

# 外语小剧场：每语言 3 套三人对话
LANG_SCENES = {
 'en': [[('A','push B now'),('B','no ammo'),('A','take mine')],
        [('A','tank left'),('B','smoke it'),('C','on it')],
        [('A','nice shot'),('B','lucky'),('A','still counts')]],
 'ru': [[('A','на точку'),('B','патроны есть?'),('A','держу')],
        [('A','танк слева'),('B','дым'),('C','иду')],
        [('A','хороший бой'),('B','ещё один'),('A','пошли')]],
 'ja': [[('A','点に行く'),('B','弾がない'),('A','持っていけ')],
        [('A','タンク左'),('B','煙を張れ'),('C','了解')],
        [('A','いい試合'),('B','もう一回'),('A','行こう')]],
 'de': [[('A','zum Punkt'),('B','keine Munition'),('A','nimm meine')],
        [('A','Panzer links'),('B','Rauch'),('C','bin da')],
        [('A','gutes Spiel'),('B','noch eins'),('A','los')]],
 'fr': [[('A','au point'),('B','pas de munitions'),('A','prends les miennes')],
        [('A','char à gauche'),('B','fumée'),('C','j\'arrive')],
        [('A','beau combat'),('B','encore une'),('A','allons-y')]],
 'es': [[('A','al punto'),('B','sin munición'),('A','toma la mía')],
        [('A','tanque izquierda'),('B','humo'),('C','voy')],
        [('A','buen combate'),('B','otra'),('A','vamos')]],
 'pt': [[('A','no ponto'),('B','sem munição'),('A','pega a minha')],
        [('A','tanque esquerda'),('B','fumaça'),('C','vou')]],
 'it': [[('A','al punto'),('B','niente munizioni'),('A','prendi le mie')],
        [('A','carro sinistra'),('B','fumo'),('C','arrivo')]],
 'tr': [[('A','noktaya'),('B','mermi yok'),('A','benimkini al')],
        [('A','tank solda'),('B','duman'),('C','geliyorum')]],
 'pl': [[('A','na punkt'),('B','brak amunicji'),('A','weź moją')],
        [('A','czołg z lewej'),('B','dym'),('C','idę')]],
}

LANG_SCENES['en'] += [[('A','need backup'),('B','coming'),('A','hurry')],
                      [('A','spotted one'),('B','where'),('C','by the church')],
                      [('A','they are pushing'),('B','hold the line'),('A','falling back')]]
LANG_SCENES['ru'] += [[('A','нужна помощь'),('B','иду'),('A','быстрее')],
                      [('A','вижу его'),('B','где'),('C','у церкви')],
                      [('A','они давят'),('B','держим'),('A','отходим')]]
LANG_SCENES['ja'] += [[('A','援護頼む'),('B','行く'),('A','早く')],
                      [('A','見つけた'),('B','どこ'),('C','教会の横')],
                      [('A','押してくる'),('B','守れ'),('A','下がる')]]
LANG_SCENES['de'] += [[('A','brauche Hilfe'),('B','komme'),('A','schnell')],
                      [('A','hab ihn'),('B','wo'),('C','an der Kirche')],
                      [('A','sie drücken'),('B','halten'),('A','zurück')]]
LANG_SCENES['fr'] += [[('A','besoin d\'aide'),('B','j\'arrive'),('A','vite')],
                      [('A','repéré'),('B','où'),('C','près de l\'église')],
                      [('A','ils poussent'),('B','tenir'),('A','reculer')]]
LANG_SCENES['es'] += [[('A','necesito ayuda'),('B','voy'),('A','rápido')],
                      [('A','lo vi'),('B','dónde'),('C','junto a la iglesia')],
                      [('A','están empujando'),('B','aguantar'),('A','retirada')]]
LANG_SCENES['pt'] += [[('A','preciso de ajuda'),('B','vou'),('A','rápido')],
                      [('A','vi um'),('B','onde'),('C','junto à igreja')]]
LANG_SCENES['it'] += [[('A','serve aiuto'),('B','arrivo'),('A','veloce')],
                      [('A','visto uno'),('B','dove'),('C','vicino alla chiesa')]]
LANG_SCENES['tr'] += [[('A','yardım lazım'),('B','geliyorum'),('A','çabuk')],
                      [('A','gördüm'),('B','nerede'),('C','kilisenin yanında')]]
LANG_SCENES['pl'] += [[('A','potrzebuję pomocy'),('B','idę'),('A','szybko')],
                      [('A','widziałem'),('B','gdzie'),('C','przy kościele')]]

HYPE = ['最後一口氣！！！','衝！！！','頂住！！！','別退！！！','拼了！','就這波！','跟他們拼了','全壓上！！！','再撐一下！！！','打回去！！！']

BULK = {
 'COMPLAINT': ['這也能輸','隊友在夢遊','守點的人呢','對面天天繞後','沒人補位'],
 'EXCUSE': ['我卡了','我在換子彈','我剛被復活','視野太差','我在修車'],
 'SNAP': ['行行行','你說的都對','呵呵','隨便','別說了'],
 'OBSERVE': ['二樓有人','右邊窗口','後面繞過來了','橋後有坦克','他們在上坡'],
 'REACT': ['掩護我','我來處理','等一下','收到'],
 'ORDER': ['守門口','分兩路','封住樓梯','壓到對面'],
 'OBJECT': ['不行','太遠','沒掩護','先等等'],
 'INSIST': ['必須上','快點','別磨嘰','聽我的'],
 'GRIPE': ['又被偷','沒人管點','打不動','心累'],
 'COMFORT': ['還有機會','穩住','別急','再來'],
 'SELF': ['我的錯','我菜','別學我','怪我'],
 'SCOUT': ['偵察給視野','狙掩護一下','別趴著','去標點'],
 'MEDIC': ['醫療跟上','醫療拉人','醫療包丟','醫療別衝前面'],
 'SUPPORT': ['支援彈藥','支援壓制','架機槍','封煙'],
 'ASSAULT': ['突擊上','突擊炸車','別怕','衝點'],
 'TANK': ['坦克壓','坦克退','坦克掩護','別卡家'],
 'FLAG': ['點空了','回點','守點','下個點'],
 'SPOT': ['標一下','標坦克','標人','閃光'],
 'GRENADE': ['扔雷','手雷呢','破片','毒氣','別站一起'],
 'SMOKE': ['封煙','煙呢','打煙','煙掩護'],
 'MEDSMOKE': ['醫療封煙','薩尼拉人','醫療在幹嘛','煙裡救人'],
 'TANKFOCUS': ['集火坦克','打側面','先打巨獸','炸車'],
 'URGENT': ['快！！！','現在！！！','別愣','馬上'],
 'MAPG': ['這圖巷戰','載具圖小心','山頭有狙','過橋小心','別跑空地'],
 'SLANG2': ['離譜','白給','急了','破防','擺爛','寄','心態','送','樂'],
 'DEFEND': ['守','別退','頂住','回防','守口子'],
 'ATTACK': ['衝','壓上','拿點','別停','推進'],
 'FLARE': ['信號彈','照明彈','標記一下','偵察信號'],
}
for _k,_v in BULK.items():
    if _k in SP:
        SP[_k] = list(dict.fromkeys(SP[_k] + _v))
CROSS_MORE += [
 ('你們那邊在打什麼','打你們'),
 ('別衝那麼猛','怕了？'),
 ('這點讓你們','不用讓'),
 ('來中路','你先來'),
 ('你們幾個人在這','你猜'),
 ('能不能好好打','不能'),
 ('這把你們穩贏','別立flag'),
 ('有沒有認真打','一直在'),
]
SCENE_TPL += [
    [('A','SCOUT'),('B','SCOUT'),('C','ORDER')],
    [('A','MEDIC'),('B','REACT'),('C','FLAG')],
    [('A','GRENADE'),('B','OBSERVE'),('C','SNAP')],
    [('A','SNAP'),('B','COMPLAINT'),('A','SLANG2')],
    [('A','TANK'),('B','AT'),('C','SNAP')],
    [('A','OBSERVE'),('B','ORDER'),('C','ATTACK')],
]

NO_VEHICLE_MAPS = {'阿爾貢森林', '法奧堡壘', '阿奇巴巴'}

SP.update({
 'TANKCREW': ['坦克往前壓','砲手準備','司機倒車','側面有反坦克','修車中','別下車','機槍壓制','上車','履帶斷了'],
 'PILOT':    ['空襲來了','炸彈投下','飛機掃射','拉起來','跳傘','空中支援','高度不夠','被咬住了'],
 'ANTIAIR':  ['打飛機','AA炮呢','飛機又來了','注意空襲','誰在打飛機'],
 'CREW':     ['車組上車','副駕看後面','駕駛開穩點','維修中','補給一下'],
})
SCENE_TPL += [
    [('A','TANKCREW'),('B','TANKCREW'),('C','ANTIAIR')],
    [('A','PILOT'),('B','ANTIAIR'),('A','PILOT')],
    [('A','CREW'),('B','TANKCREW'),('C','CREW')],
    [('A','PILOT'),('B','REACT'),('C','PILOT')],
]

SP.update({
 'SYNERGY': ['坦克掩護我上去','步兵跟坦克走','幫我修一下車','上我車','坦克別壓我','步兵上車','騎兵帶我一段',
             '車上火力掩護','跟我車後','別擋車道','載具先上我掩護','一起推這個點'],
})
SCENE_TPL += [
    [('A','SYNERGY'),('B','TANKCREW'),('C','REACT')],
    [('A','CREW'),('B','SYNERGY'),('A','SYNERGY')],
    [('A','SYNERGY'),('B','PILOT'),('C','ANTIAIR')],
    [('A','TANKCREW'),('B','SYNERGY'),('C','SYNERGY')],
]

# 组合生成器：动词 × 目标 × 语气，几百种喊话
GEN_V = ['壓','衝','封','打','守','繞','撤','集火','標','修','上','跟','推','拉','盯']
GEN_O = ['點','樓','橋','路口','側翼','後面','車','煙','坦克','房子','樓梯','窗口','大路']
GEN_S = ['！','！！','！！！','啊','快','了']
GEN_TPL = ['{v}{o}{s}','{v}下{o}{s}','別{v}{o}','{o}有人','{o}沒人守','快{v}{o}{s}','{v}那個{o}{s}']

GEN_OBJ_BY_V = {
    '修': ['車', '坦克', '載具'],
    '上': ['車', '坦克', '樓', '樓梯'],
    '推': ['車', '坦克', '點', '大路'],
    '拉': ['車', '點', '側翼'],
    '封': ['橋', '路口', '大路', '煙', '房子', '樓梯'],
    '守': ['點', '樓', '橋', '路口', '房子', '樓梯', '窗口'],
    '繞': ['側翼', '後面', '房子', '樓梯', '大路'],
    '撤': ['點', '樓', '側翼', '後面', '大路'],
    '集火': ['車', '坦克', '點', '窗口', '樓'],
    '盯': ['點', '樓', '橋', '路口', '側翼', '後面', '車', '坦克', '窗口'],
    '跟': ['車', '坦克', '樓', '大路'],
}


GEN_LOC = ['點', '樓', '橋', '路口', '側翼', '後面', '房子', '樓梯', '窗口', '大路']


def _gen_call(ctx):
    tpl = ctx.rnd.choice(GEN_TPL)
    v = ctx.rnd.choice(GEN_V)
    if '有人' in tpl or '沒人守' in tpl:
        o = ctx.rnd.choice(GEN_LOC)
    else:
        o = ctx.rnd.choice(GEN_OBJ_BY_V.get(v, GEN_O))
    return tpl.format(v=v, o=o, s=ctx.rnd.choice(GEN_S))



# ================= 追加内容（v7.29） =================
SCENES += [
    [('A', 'KSKBL 是什麼'), ('B', '康神開播了'), ('C', '真的假的'), ('A', '我去看看')],
    [('A', '咂啤'), ('B', '你又刷什麼'), ('A', '我也不知道 跟風的'), ('B', '那你停一下')],
    [('A', '對面那個怎麼一動不動'), ('B', '在等隊友'), ('C', '他是屍體吧'), ('A', '那他剛剛動了')],
    [('A', '誰去換個點'), ('B', '我去'), ('A', '你剛才也這麼說'), ('B', '這次是真的')],
    [('A', '我沒彈藥了'), ('B', '找支援兵'), ('C', '我就是 但那是我自己'), ('A', '你給自己留著吧')],
    [('A', '你能不能別擋我槍口'), ('B', '我又沒動'), ('A', '就是因為你沒動')],
    [('A', '這車誰開的'), ('B', '我'), ('A', '能不能別往牆上開'), ('B', '牆自己跑過來的')],
    [('A', '小心煙裡有人'), ('B', '放心 我聽得到'), ('C', '煙裡什麼都看不見'), ('B', '我就是說我聽得到')],
    [('A', '我們是不是走錯路了'), ('B', '跟著人多的走'), ('A', '人多的也停下來了'), ('C', '那就問問'), ('B', '沒人說話')],
    [('A', '我剛才好像打到自己人'), ('B', '看清楚再開槍'), ('A', '我看清楚了'), ('B', '那是誰'), ('A', '不重要')],
    [('A', '誰佔了點'), ('B', '不知道'), ('C', '我剛佔的'), ('A', '那你站那別動'), ('C', '已經跑了')],
    [('A', '我這把要認真了'), ('B', '你上次也說'), ('A', '上次不算'), ('C', '上上次也這麼說')],
    [('A', '來個人幫我看後面'), ('B', '後面沒人'), ('A', '你看了嗎'), ('B', '我猜的')],
    [('A', '對面狙太準了'), ('B', '找掩體'), ('A', '掩體後面也有狙'), ('C', '那我們瞄準掩體')],
    [('A', '我卡到牆裡了'), ('B', '怎麼卡進去的'), ('A', '不知道 就跳了一下'), ('C', '跳一下就進去 那你怎麼出來')],
    [('A', '我發現一個超好笑的事'), ('B', '說'), ('A', '我居然還活著'), ('B', '笑點在哪'), ('A', '你沒看見前面那堆屍體嗎')],
    [('A', '天黑了 看不見'), ('B', '開夜視'), ('A', '這是一戰'), ('B', '那當我沒說')],
    [('A', '今天的隊友有點安靜'), ('B', '都在打字'), ('A', '打字給誰看'), ('C', '給對面看吧')],
    [('A', '我們要不要換個打法'), ('B', '比如'), ('A', '不送了'), ('B', '那不習慣')],
    [('A', '誰在對面喊話'), ('B', '聽不懂'), ('A', '好像是讓我們投降'), ('B', '那你怎麼回'), ('A', '我扔了顆雷')],
    [('A', '這回合結束了我就去睡覺'), ('B', '你上一回合也是這麼說'), ('A', '這一回合不一樣'), ('C', '哪裡不一樣'), ('A', '我真的睏了')],
    [('A', '剛才那個補給兵人呢'), ('B', '跑對面去了'), ('A', '帶著我的彈藥跑了'), ('B', '他是對面的補給兵嗎'), ('A', '……')],
]
SP['OBSERVE'] += ['對面在等什麼','那邊有反光','有人跑過去了','別回頭 我看著','聽起來像腳步聲','他們好像沒子彈了',
                  '煙散了嗎','剛才那槍很近','有人趴在那邊']
SP['ORDER'] += ['散開一點','別全擠一個方向','找掩體','等煙滅','兩個人一組','先救人','壓著槍別急']
SP['OBJECT'] += ['我可不確定','慢著','讓我想想','別問我','隨便吧','行吧']
SP['FLAG'] += ['這個點還有誰','別讓人繞進來','有人過去看看嗎','點裡什麼情況']
SP['GRIPE'] += ['打了半天沒進展','沒人說話','我們是不是少人了','這武器真難用','卡了三次了']


# ================= 1917wymj 梗（v7.37） =================
SCENES += [
    [('A', '1917wymj？'), ('B', '你也在玩？'), ('A', '我問問 這局禁不禁'), ('C', '皇帝還沒發話')],
    [('A', '誰在趴著'), ('B', '1917wymj 的都趴著'), ('C', '站著的都在跑點'), ('A', '那我也趴')],
    [('A', 'kb bu ti ?'), ('B', '踢誰'), ('A', '踢對面那個 WO_TM_CALL_110'), ('B', '他好像是皇帝的人')],
    [('A', '皇帝說這局不能用 1917wymj'), ('B', '那他用的是什麼'), ('A', '1917wymj 的親戚'), ('C', '那就是 1917wymj')],
    [('A', '別打雞哥'), ('B', '打了會怎樣'), ('A', '皇帝直接把你踢出這局'), ('B', '那我繞著他走')],
    [('A', 'WO_TM_CALL_AAA 又在對面'), ('B', '他打得準嗎'), ('A', '準 一整局都在趴著打'), ('C', '那他也是 1917wymj')],
    [('A', '服規寫著禁 1917wymj'), ('B', '那為什麼十個人趴著'), ('A', '他們說那是擔架'), ('B', '擔架不就是 1917wymj')],
    [('A', '我這把打 1917wymj'), ('B', '那你占點嗎'), ('A', '我趴著占'), ('C', '點不會自己跑過來')],
]
