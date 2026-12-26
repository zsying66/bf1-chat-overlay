# -*- coding: utf-8 -*-
"""环境闲聊 v3：人设生成器 + 多语言 + 少量固定池"""
import os, importlib.util, time

_here = os.path.dirname(os.path.abspath(__file__))
try:
    _spec = importlib.util.spec_from_file_location('bf1_lines_amb', os.path.join(_here, 'lines.py'))
    _lines = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_lines)
except Exception:
    _lines = None

OPS_LINES = ['守這個區','別讓對面推進來','守住這個點','壓上去','別退','頂住','往前壓','頂住']
FLAG_HINT = ['對面偷點了','回點看一下','點沒人管','有人去守點嗎','別讓對面偷點']
LIFE_AMBIENT = ['等下吃什麼', '打完這把睡了', '外面在下雨', '上班摸魚中', '貓又踩我鍵盤', '耳機沒電了', '手機快沒電', '好睏']
LINES = ['這圖我熟', '誰在丟煙', '我彈匣空了', '別堵門口', '穩住', '扶我一下', '對面在哪', '我沒血了']
LANG_LINES = {
    'en': ['push the point', 'watch your flank', 'medic pls', 'nice shot', 'fall back'],
    'ru': ['иду на точку', 'прикрой меня', 'снайпер слева', 'отходим'],
    'ja': ['目標へ行こう', '医療兵！', '敵は左', '下がれ'],
    'de': ['zum Ziel', 'Deckung!', 'Feind links', 'zurück'],
    'fr': ['on pousse', 'à couvert', 'ennemi à gauche'],
    'es': ['vamos al objetivo', 'cúbreme', 'enemigo a la izquierda'],
    'pt': ['vamos', 'cobre-me', 'inimigo à esquerda'],
    'it': ['andiamo', 'coprimi', 'nemico a sinistra'],
    'tr': ['hedefe', 'beni koru', 'solda düşman'],
    'pl': ['na cel', 'osłaniaj mnie', 'wróg z lewej'],
}

LANG_LINES.update({
 'en': ['push B','watch your flank','medic pls','nice shot','fall back','need ammo','on me','cover me','they\'re flanking','falling back','good game','my bad','too quiet','one more push','tank incoming','smoke it'],
 'ru': ['иду на точку','прикрой меня','снайпер слева','отходим','нужна аптечка','я внизу','танк справа','пошли','не лезь','я ранен','хорошая игра'],
 'ja': ['目標へ行こう','医療兵！','敵は左','下がれ','弾がない','援護しろ','もう一度','静かだな','タンク来た','煙を張れ','ありがとう'],
 'de': ['zum Ziel','Deckung!','Feind links','zurück','Munition!','Sanitäter!','deckt mich','Panzer kommt','zu ruhig','gutes Spiel'],
 'fr': ['on pousse','à couvert','ennemi à gauche','reculer','des munitions','médic !','couvre-moi','trop calme','char en vue','bien joué'],
 'es': ['vamos al objetivo','cúbreme','enemigo a la izquierda','retirada','munición','médico','tanque','muy tranquilo','buena partida'],
 'pt': ['vamos','cobre-me','inimigo à esquerda','recuar','munição','médico','tanque','muito quieto','bom jogo'],
 'it': ['andiamo','coprimi','nemico a sinistra','indietro','munizioni','medico','carro armato','tranquillo','bella partita'],
 'tr': ['hedefe','beni koru','solda düşman','geri çekil','mermi','doktor','tank geliyor','çok sessiz','iyi oyun'],
 'pl': ['na cel','osłaniaj mnie','wróg z lewej','wycofać się','amunicja','medyk','czołg','za spokojnie','dobra gra'],
})

PLUGIN = {'name': 'ambient'}
_last = {'t': 0.0}

def on_tick(ctx):
    if ctx.cfg.get('war_mode', True):
        return
    if ctx.cfg.get('_war'):
        return
    if not ctx.cfg.get('_in_match', True):
        return
    mode = ctx.cfg.get('chat_mode', 'normal')
    if mode in ('reports', 'silent'):
        return
    now = time.time()
    min_gap = {'normal': 9, 'immersive': 6, 'banter': 22}.get(mode, 9)
    if now - _last['t'] < min_gap:
        return
    rate = float(ctx.cfg.get('chatter_rate', 0.12))
    if mode == 'immersive':
        rate = min(0.2, rate * 2.5)
    elif mode == 'banter':
        rate = rate * 0.4
    if ctx.rnd.random() >= rate:
        return
    _last['t'] = now
    ids = list(ctx.app.name_map.keys()) or [0]
    idx = ctx.rnd.choice(ids)
    if ctx.cfg.get('_mode') == 'ops' and ctx.rnd.random() < 0.25:
        ctx.say(ctx.name_of(idx), ctx.pick(OPS_LINES), 'team')
        return
    if ctx.rnd.random() < 0.15 and ctx.cfg.get('_flags'):
        ctx.say(ctx.name_of(idx), ctx.pick(FLAG_HINT), 'team')
        return
    lang = ctx.lang(idx)
    if lang == 'zh' and ctx.rnd.random() < 0.35:
        text = ctx.pick(LIFE_AMBIENT)
    elif lang == 'zh' and _lines is not None and ctx.rnd.random() < 0.65:
        text = _lines.gen_line(ctx.rnd, ctx.personality(idx))
    elif lang in LANG_LINES and ctx.rnd.random() < 0.8:
        text = ctx.pick(LANG_LINES[lang])
    else:
        text = ctx.pick(LINES)
    chan = 'all' if ctx.rnd.random() < 0.2 else 'team'
    ctx.say(ctx.name_of(idx), ctx.transform(idx, text), chan)

LANG_LINES['en'] += ['enemy on the roof','behind us','revive me','grenade!','we lost B','push through smoke','wait for me','almost there','sniper','no cover']
LANG_LINES['ru'] += ['враг на крыше','сзади','подними','граната','потеряли точку','через дым','подожди','почти','снайпер','нет укрытия']
LANG_LINES['ja'] += ['屋上に敵','後ろ','起こして','手榴弾','点を失った','煙の中','待って','あと少し','狙撃手','遮蔽物なし']
LANG_LINES['de'] += ['Feind auf dem Dach','hinter uns','wiederbeleben','Granate','Punkt verloren','durch den Rauch','warte','fast da','Scharfschütze']
LANG_LINES['fr'] += ['ennemi sur le toit','derrière','réanime-moi','grenade','point perdu','à travers la fumée','attends','presque','sniper']
LANG_LINES['es'] += ['enemigo en el tejado','detrás','revíveme','granada','perdimos el punto','por el humo','espera','casi','francotirador']
LANG_LINES['pt'] += ['inimigo no telhado','atrás','revive-me','granada','perdemos o ponto','pelo fumo','espera','quase','sniper']
LANG_LINES['it'] += ['nemico sul tetto','dietro','rianimami','granata','punto perso','attraverso il fumo','aspetta','quasi','cecchino']
LANG_LINES['tr'] += ['çatıda düşman','arkamızda','kaldır beni','el bombası','noktayı kaybettik','dumanın içinden','bekle','neredeyse','keskin nişancı']
LANG_LINES['pl'] += ['wróg na dachu','za nami','podnieś mnie','granat','straciliśmy punkt','przez dym','czekaj','prawie','snajper']

LANG_LINES['en'] += ['hold this angle','need smoke','behind the wall','rotate','push together','enemy sniper','cover the door']
LANG_LINES['ru'] += ['держим угол','нужен дым','за стеной','меняем позицию','вместе','снайпер','прикрой дверь']
LANG_LINES['ja'] += ['ここを守れ','煙を頼む','壁の後ろ','移動する','一緒に行く','敵の狙撃手','ドアを守れ']
LANG_LINES['de'] += ['Winkel halten','Rauch','hinter der Mauer','rotiere','zusammen','Feindschütze','deck die Tür']
LANG_LINES['fr'] += ['tiens cet angle','fumée','derrière le mur','on tourne','ensemble','sniper ennemi','couvre la porte']
LANG_LINES['es'] += ['aguanta el ángulo','humo','detrás del muro','rotar','juntos','francotirador','cubre la puerta']
LANG_LINES['pt'] += ['segura o ângulo','fumaça','atrás do muro','rodar','juntos','sniper','cobre a porta']
LANG_LINES['it'] += ['tieni l\'angolo','fumo','dietro il muro','ruota','insieme','cecchino','copri la porta']
LANG_LINES['tr'] += ['açıyı tut','duman','duvarın arkası','dön','birlikte','keskin nişancı','kapıyı koru']
LANG_LINES['pl'] += ['trzymaj kąt','dym','za ścianą','obrót','razem','snajper','osłoń drzwi']

