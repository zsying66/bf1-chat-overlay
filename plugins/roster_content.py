# -*- coding: utf-8 -*-
"""随机台词库：旧版小剧场/多语言素材 + 攻防、互怼、疑惑与点名脚本。

这里只负责挑选「谁说 / 说什么」，真实 AI 名册和频道由 roster_chat 决定。
脚本中的 token:
  * ally / enemy : 玩家的己方 / 敌方（所有模式都可用）
  * atk / def    : 攻方 / 守方（仅具有明确攻守身份的模式使用）
"""
import importlib.util
import os
import random
import re

import roster_deck
import roster_calendar
import roster_topics_more as MORE
from roster_topics import (PRO_REACTION_DIALOGS, PRO_REACTION_SOLO,
                           TOPIC_SCENES, TOPIC_SOLO)

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_peer(name):
    path = os.path.join(HERE, name + '.py')
    spec = importlib.util.spec_from_file_location('_bf1_roster_%s' % name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


SMART = _load_peer('smart_chat')
EXTRA = _load_peer('normal_extra')

# 原版素材里有少量很重的辱骂/性相关用语。不把它们送进浮窗。
_HARSH = re.compile(
    r'(你[妈媽]|他[妈媽]的?|妈的|媽的|nmsl|操你|草你|肏|幹你|干你|'
    r'狗东西|狗東西|废物|廢物|脑残|腦殘|智障|弱智|白痴|白癡|孤儿|孤兒|'
    r'去死|该死|該死|人渣|贱|賤|屌|屄|屎|自杀|自殺|废物|廢材|废柴|'
    r'畜牲|畜生|杂种|雜種|婊|禽兽|禽獸)',
    re.I)

_PLACEHOLDER = re.compile(r'\{[^{}]+\}|%[0-9.]*[sdf]|\[[^\]]*\]|\bNone\b', re.I)

# 非攻防模式不应出现「守点 / 压点 / 回防 / attacker」这类分边语义。
_NONAD = re.compile(
    r'(攻|守|點|点|占|佔|目標|目标|推進|推进|壓上|压上|前壓|前压|回防|'
    r'防線|防线|側翼|侧翼|繞後|绕后|偷點|偷点|奪點|夺点|衝點|冲点|'
    r'戰壕|战壕|掩體|掩体|前線|前线|兵力|增援|失守|拿下|攻勢|攻势|'
    r'進攻|进攻|衝鋒|冲锋|反攻|撤|卡點|卡点|據點|据点|壓進|压进|壓住|压住|'
    r'\b(attack\w*|defend\w*|defen[cs]e|objective|push\w*|hold|flank\w*|'
    r'retreat\w*|reinforce\w*|trench\w*|flag|point|base|falling back|fall back|'
    r'cover me|need backup|smoke it|take the|on the point)\b)',
    re.I)


def _good(text):
    t = str(text or '').replace('\r', ' ').replace('\n', ' ').strip()
    if not t or len(t) > 80:
        return ''
    if _HARSH.search(t) or _PLACEHOLDER.search(t):
        return ''
    return t


def _scene_lines(scene):
    out = []
    for x in scene:
        if isinstance(x, (tuple, list)):
            if len(x) >= 2 and isinstance(x[0], str) and len(x[0]) <= 2:
                x = x[1]
            else:
                continue
        t = _good(x)
        if t:
            out.append(t)
    return out


def _dedupe(scenes, key=None):
    seen = set()
    out = []
    for sc in scenes:
        if not sc or len(sc) < 1:
            continue
        k = key(sc) if key else '|'.join(sc)
        if k in seen:
            continue
        seen.add(k)
        out.append(sc)
    return out


def _nonad_ok(lines):
    return not any(_NONAD.search(t) for t in lines)


# ---------------- 旧版游戏内小剧场 ----------------
_smart_scenes = []
for sc in SMART.SCENES[:47]:
    lines = _scene_lines(sc)
    if 2 <= len(lines) <= 5 and len(set(lines)) >= 2:
        _smart_scenes.append(lines)

_extra_scenes = []
for sc in EXTRA.NSCENES:
    lines = _scene_lines(sc)
    if 2 <= len(lines) <= 5 and len(set(lines)) >= 2:
        _extra_scenes.append(lines)

BANTER_SCENES_ALL = _dedupe(_smart_scenes + _extra_scenes)
BANTER_SCENES_TEAM = _dedupe([s for s in BANTER_SCENES_ALL if _nonad_ok(s)])

# 仅给非攻防模式用的「通用队内交流」，不含攻/守/点等立场词。
TEAM_COMM_SOLO = [
    "我掉了，医疗兵看看我！",
    "医疗兵过来一下，我还能救！",
    "谁还有弹药？给我补一个弹匣。",
    "有人绕后了，小心背后！",
    "狙击手在二楼窗口，别露头。",
    "这波打得漂亮，继续！",
    "跟我走，我探一下前面。",
    "别站一块，散开点。",
    "对面那个狙挺准的，注意点。",
    "坦克来了，找掩体！",
    "有人吗？我这儿顶不住了。",
    "谢谢你刚才拉我。",
    "手雷！快躲开！",
    "刚才谁打我？出来单挑。",
    "我这边安全，可以过来。",
    "刚才那一枪，我认。",
    "谁把我的载具开走了？",
    "这局的手感还行。",
    "我的准星今天状态不错。",
    "队友帮我架一下，我换弹。",
    "别急着走，等等我。",
    "需要弹药！",
    "谁有弹药？",
    "补个弹匣！",
    "需要医疗包！",
    "谁有医疗包？",
    "需要救援！",
    "医疗兵救我！",
]

TEAM_COMM_DIALOGS = [
    ["医疗兵在吗？我倒了。", "看到了，坚持住，我过来。", "谢了，拉我起来继续。"],
    ["谁还有弹药？", "我这儿有。", "好，拿完一起走。"],
    ["我枪法今天好差。", "没事，我比你还差。", "那这局有救了。"],
    ["小心，后面有人！", "哪边？", "右侧，刚绕过去。"],
    ["这图的烟真大。", "烟里什么都看不见。", "所以我只听脚步。"],
    ["我换弹，帮我看一下。", "放心，我看着。", "好，我回来了。"],
    ["谢谢你刚才拉我。", "小事，别急着又倒。", "尽量。"],
    ["刚才那一枪漂亮。", "运气，蒙的。", "蒙进也算。"],
    ["这局手感热起来了。", "别立flag。", "我什么都没说。"],
]

# 非攻防模式里也允许带火气的队内交流；不使用攻/守/点等立场词。
TEAM_HOT_SOLO = [
    "我的ping又炸了，这怎么打？",
    "刚才明明打中了，怎么不掉血？",
    "谁把载具开跑了？也不带我一个？",
    "别再挤一个门了行不行，全堵死了！",
    "这都能空枪？我自己都看不下去了。",
    "延迟这么高，我是在打幻灯片吗？",
    "刚才谁抢我人头了？出来报个数。",
    "救命，我都不动了还在挨打。",
    "不是，这子弹是会拐弯吗？",
    "谁又在后面蹲着不出来？",
    "我这个位置根本没人补，急死了。",
    "这都打不中，我今天手是借来的吗？",
    "别催了，换弹呢，能不能等我一下？",
    "刚才那枪差一点点，气死我了。",
    "能不能看看队友位置再开火？",
    "又开始各打各的了，真是没脾气。",
]

TEAM_HOT_DIALOGS = [
    ["我这儿延迟两百多了，你们卡不卡？", "卡，我都瞬移了。", "怪不得我刚才那枪空了。"],
    ["谁把载具开走了？也不等我。", "我以为你上来了。", "我在出生点看着你开远，真行。"],
    ["刚才明明打中了，为什么不掉血？", "你是不是打空气了。", "我保证准星在他身上，真气人。"],
    ["别全挤一个门，行不行？", "我也想走别的路，被炸回来了。", "那就等人少一点再过去。"],
    ["你刚才那枪是怎么空掉的？", "手抖了不行吗。", "抖得挺有规律，每枪都歪。"],
]

# ---------------- 旧版 smart_chat 的随口接话 ----------------
THUNDER_SOLO = [
    "pro哥来了，闲人回避。",
    "这枪法？这是挂？不是，是pro哥来了。",
    "pro哥个鬼，一群noob！",
    "菜就多练，别怪延迟。",
    "你这枪法是跟谁学的？",
    "急了？他急了！",
    "破防了？我还没出力呢。",
    "这波操作，铜牌看了都摇头。",
    "noob是不是都扎堆在我身边？",
    "别送了，再送装备都给你送毕业了。",
    "嘴上功夫这么强，怎么战绩这么安静？",
    "你也不看看自己战绩再说话。",
    "有本事单挑，别在公屏打字。",
    "这就破防了？我还没认真。",
    "兄弟，你是在用脚玩吗？",
    "菜不是你的错，出来现眼就是你的不对了。",
    "你们队是不是没人了？怎么全是noob。",
    "别慌，对面只是会玩，不是挂。",
    "这也能怪队友？我看了都想笑。",
    "你是不是把鼠标拿反了？",
    "刚才是谁在喊“我能行”？",
    "你的嘴比枪准多了。",
    "KD能看吗？不能看就少说两句。",
    "别装了，你刚才那枪我都替你尴尬。",
    "我还没用力，你们怎么就倒了？",
    "别光打字，倒是支棱起来啊。",
    "菜就菜，别把锅甩给网络。",
    "你们是在打游戏还是在送快递？",
    "兄弟，换个游戏吧，这游戏不太适合你。",
    "一群noob，打起来比打靶还轻松。",
]
for _pool in SMART.PRO.values():
    for _t in _pool or []:
        _t = _good(_t)
        if _t and _t not in THUNDER_SOLO:
            THUNDER_SOLO.append(_t)

THUNDER_DIALOGS = [
    ["你刚才那枪打哪呢？", "打你脸上。", "有本事单挑。", "来啊，怕你？"],
    ["队友别送了。", "你先管好你自己。", "别吵了，都在送。", "就你最菜还话多。"],
    ["你會不會玩？", "不會，你教我？", "菜就多練。", "你除了嘴还有别的东西吗？"],
    ["誰把坦克開走的？", "我借的。", "還我。", "不还，有本事来拿。"],
    ["你们那边有活人吗？", "有，都在等你。", "等我送快递？", "等你看清自己的战绩。"],
    ["對面別一直蹲了。", "我們這叫戰術。", "蹲到結束也算戰術？", "總比你們送得快好。"],
    ["你們薩尼是擺設？", "先救自己吧。", "我至少还会按左鍵。", "你按的是嘲諷鍵吧。"],
    ["这局你们输定了。", "口气不小，成绩呢？", "打你们不需要成绩。", "先把KD打正再放狠话吧。"],
    ["pro哥来了，快跑。", "跑什么？他又不是神。", "刚才那个一打四的……", "当我没说。"],
    ["别打了，你们全在送。", "送了这么久，你也才这点人头？", "急了急了。", "我急什么，我在看猴戏。"],
    ["你是不是开了？", "开了，开了个自信。", "那怎么还打不中人？", "这叫节目效果。"],
]

# ---------------- 生活/游戏外：旧文件自带 LIFE + 补几句完整小剧场 ----------------
OFFTOPIC_SCENES = []
for _cat, _lines in SMART.LIFE.items():
    _ls = [_good(x) for x in _lines]
    _ls = [x for x in _ls if x]
    if len(_ls) >= 2:
        OFFTOPIC_SCENES.append(_ls[:4])

OFFTOPIC_SCENES += [
    ["打完这局吃什么？", "火锅，谁请客？", "谁赢谁请。", "那当我没问。"],
    ["你明天不用上班吗？", "要，但是我决定先不想。", "我也是，越想越困。", "那就再打一把。"],
    ["今天好冷。", "冷得我手都不想握鼠标。", "你刚才不还打得挺准？", "那是冷得发抖，凑巧。"],
    ["我家猫刚才踩我键盘上了。", "然后呢？", "然后我技能放反了。", "这锅猫背。"],
    ["手机只剩9%的电了。", "充电啊。", "充着电打，手被线拽住了。", "这就是你这么菜的理由？"],
    ["刚才外卖到了，我先去拿一下。", "你挂机？", "两分钟，很快。", "慢慢吃，我们等你送。"],
    ["昨晚没睡好，今天反应好慢。", "怪床。", "怪手机。", "怪你非要打这一把。"],
    ["这局打完我得去写作业了。", "你不是早就毕业了吗？", "单位还有报告。", "那还是打游戏吧。"],
    ["你听，楼下在装修。", "怪不得你一直打不准。", "这锅电钻背。", "电钻：又是我。"],
    ["周末有人出去玩吗？", "我，去哪？", "床上，梦里。", "算我一个。"],
    ["今天天气不错，打完这局出去走走吧。", "真的？", "假的，我随口一说。", "就知道。"],
    ["刚才B站刷到一个特别好笑的视频。", "发我看看。", "得等打完这局了。", "那先笑完再打也行。"],
]

# 游戏里的情绪与破防：掉线、空枪、被炸、载具被开走等，不是攻防口号。
GAME_FEEL_SCENES = [
    ["刚才那一枪明明打中了，怎么没掉血？", "你是不是打空气了？", "我准星明明在他身上！", "那可能是你俩有缘无分。"],
    ["这ping怎么又跳了？", "多少？", "刚才三百多，我人都瞬移了。", "怪不得你刚才是飘过去的。"],
    ["谁又把载具开走了？", "我借一下。", "借你倒是说一声啊！", "说了你还能让我开吗？"],
    ["刚换了弹匣就被人摸屁股，服了。", "你不是说后面交给你吗？", "我是说交给我看，不代表我能挡住。", "好一个文字游戏。"],
    ["医疗兵就在我旁边跑过去了。", "他可能没看见你。", "我按了三次求救，他是瞎吗？", "可能他忙着救别人。", "行吧，是我命不好。"],
    ["刚才那颗手雷就差一点扔我脚下了。", "然后呢？", "然后我就回部署界面了。", "至少这次死得很清楚。"],
    ["这都能空枪？我服了。", "手抖了不行吗？", "你那叫手抖？你那是枪口朝天上。", "我在打飞机，不行吗。"],
    ["今天是不是不适合打游戏？", "怎么了？", "三局了，一局比一局抽象。", "别急，下一局可能更抽象。"],
    ["我刚冲出去就被三个人集火了。", "那你还冲？", "我以为你们在后面。", "我们在后面看你冲。"],
    ["谁抢了我的人头？", "我啊。", "你不是在另一个方向吗？", "我特地绕过来抢的。", "好家伙，比打敌人还积极。"],
    ["我就蹲下来换个弹，怎么就被炸飞了？", "可能是你蹲的位置太显眼。", "蹲在墙后面还显眼？", "对面的炮不同意你的说法。"],
    ["刚才那波差点就站住了。", "差多少？", "差我活着。", "那确实差得有点多。"],
    ["我开始怀疑是我鼠标的问题了。", "你的鼠标怎么了？", "它老是往人旁边偏。", "有没有可能，它只是如实反映了你的水平。"],
    ["别催别催，我还在找敌人。", "敌人在你脸上。", "啊？", "现在你找到了。"],
    ["我掉了。", "掉线还是掉了？", "有区别吗？", "有，掉线还能连回来。"],
    ["今天这服务器是不是在针对我？", "你想多了吧。", "我一露头就被狙。", "问题可能不在服务器。"],
    ["刚看到人想开枪，结果卡了一下。", "卡成什么样？", "等我画面恢复，我已经在部署界面了。", "那确实卡得挺关键。"],
    ["谁在语音里突然笑那么大声？", "我。", "我被炸死了很好笑吗？", "不是，你的姿势飞得挺有创意。"],
    ["我需要换个地方，这位置待不下去了。", "为什么？", "三颗雷都往我这儿扔。", "要不你反思一下自己占的位置？"],
    ["刚才我明明往后退了，怎么还炸到？", "你退到雷上了。", "……当我没问。"],
]

# 扩充生活/游戏外小剧场，保持随机性，不涉及攻防。
OFFTOPIC_SCENES += [
    ["你手机怎么一直在响？", "群里有人发表情包。", "那你倒是回啊。", "回了，我发的就是表情包。"],
    ["刚才看到个视频说熬夜会变笨。", "那你害怕吗？", "怕，所以我决定白天再睡。", "算盘打得挺响。"],
    ["便利店关东煮今天打折。", "然后呢？", "然后我买了两份。", "怪不得你刚才一直不动。"],
    ["我突然好想吃烧烤。", "现在？", "就现在，饿得瞄不准。", "那你是本来就不准吧。"],
    ["今天走了两万步，腿要断了。", "你去干嘛了？", "陪人逛街。", "比打游戏累多了。"],
    ["我家狗又把拖鞋叼走了。", "单脚跳着去拿的？", "一只脚，手里还端着饭。", "画面感太强了。"],
    ["刚刚差点把洗发水当沐浴露用了。", "然后呢？", "闻了一下，及时止损。", "你的人生充满了惊险。"],
    ["你那边怎么有风声？", "窗户没关。", "不冷吗？", "冷，但我懒得起来。"],
    ["明天终于放假了。", "真的？", "假的，我逗你开心。", "那你现在让我很不开心。"],
    ["听说喝热水能解决一切问题。", "那感情问题呢？", "多喝热水。", "行，你赢了。"],
    ["今天谁做饭？", "外卖。", "又外卖？", "外卖也是饭，别歧视它。"],
]

BANTER_SCENES_ALL = _dedupe(BANTER_SCENES_ALL + GAME_FEEL_SCENES)
BANTER_SCENES_TEAM = _dedupe([s for s in BANTER_SCENES_ALL if _nonad_ok(s)])

# 一方被压着打时的气氛对话。弱势方破防/泄气，优势方阴阳/劝降。
# 两种模式都能用，所以里面同样不放“点/攻/守/兵力”等攻防专属词。
MOOD_WEAK_SOLO = [
    "不是吧，这也能被翻？",
    "我们是不是该提前认输了……",
    "我尽力了，真的带不动了。",
    "对面这是打了什么？怎么一个个跟开了似的。",
    "别救了，救起来也是再送一次。",
    "这局还能打吗？我怎么越打越回去了。",
    "我怀疑我们玩的不是同一个游戏。",
    "谁来告诉我这波怎么打？",
    "算了，我躺平了，你们随意。",
    "再来一波我就真破防了。",
    "我是不是该反思一下今天为什么要开这把？",
    "已经这样了，下一把赶紧的吧。",
    "差距这么大还打什么，我都想退了。",
    "你们谁还有心情？反正我没了。",
    "对面别杀了，我认输还不行吗。",
    "我也想说稳，可我们这也没有稳啊。",
    "我现在只想知道这把什么时候结束。",
    "都冷静点，输已经够难受了。",
    "别互相怪了，是我们都被打懵了。",
    "真服了，怎么会一点脾气都打不出来。",
    "这还怎么打？我连枪都不想抬了。",
    "谁来带带我，我今天真的是拖油瓶。",
    "绷不住了，我们这是在给对方送温暖吗？",
    "别问我战术，我现在脑子一片空白。",
    "我感觉再撑下去也只是晚一点输。",
    "对面能不能放个水，让我好歹有点参与感。",
    "我们是不是该开个会总结一下为什么这么惨？",
    "我承认我菜，但也不至于全队一起菜吧。",
]

MOOD_STRONG_SOLO = [
    "别挣扎了，早点结束对大家都好。",
    "差距已经这么大了，你们还想翻？",
    "要不你们商量一下，怎么体面地结束？",
    "我还没出力，你们怎么就快不行了？",
    "谢谢对面的送分，这局稳了。",
    "你们是不是该换把武器了？",
    "别灰心，至少你们一直在努力送。",
    "差距有点大，我都开始不好意思了。",
    "现在放弃，我会记住你们的慷慨的。",
    "再坚持一下，马上就不用坚持了。",
    "挺好的一局，就是有一边不太经打。",
    "你们还有人在认真打吗？我怎么没看出来。",
    "别急，慢慢来，反正也追不上了。",
    "我都不忍心继续了，你们给点反应啊。",
    "比分这么刺眼，你们看着不难受吗？",
    "稳了稳了，对面已经开始互相检讨了。",
    "这局不怪你们，主要是我们比较像人在打。",
    "你们现在退，我保证不笑太大声。",
    "就这？我还以为得多打一会儿。",
    "谢谢配合，下一把记得选简单一点。",
    "你们连破防的样子都这么整齐。",
    "继续努力，再输几把说不定就赢了呢。",
    "别急，翻盘不存在的。",
    "我已经在考虑下一把玩什么了，你们呢？",
    "你们这配合，挺有默契地一起送啊。",
    "要不我让一只手？免得你们说欺负人。",
    "别咬牙了，咬碎了也追不回来。",
    "你们打得挺努力的，就是努力的方向不太对。",
]

MOOD_STRONG_HINTS = [
    "试着翻一下呗，虽然结果不会变。",
    "你们现在只需要一个奇迹，而奇迹一般不来。",
    "别灰心，输着输着就习惯了。",
    "要不要提前商量下一把玩什么？",
    "再这样下去，我都要同情你们了。",
]
MOOD_STRONG_SOLO += MOOD_STRONG_HINTS

# ---------------- 攻防模式：攻/守角色专有 ----------------
# Keep the non-tactical colour at roughly one third of normal chatter:
# tactical(+multilang) ~2/3, banter/thunder/off-topic ~1/3.
MODE_WEIGHTS = [
    ('tactical', 43), ('topics', 24), ('banter', 10), ('multilang', 7),
    ('thunder', 7), ('offtopic', 9),
]

# Flatten the original topic catalogue.  These lines are about games, gear and
# daily life, so unlike a live tactical callout they are not gated on whether a
# vehicle slot happens to be active in this particular match.
TOPIC_SOLO_LINES = []
for _topic_name, _topic_lines in TOPIC_SOLO.items():
    for _line in _topic_lines:
        _clean = _good(_line)
        if _clean:
            TOPIC_SOLO_LINES.append(_clean)
TOPIC_SCENE_LINES = []
for _scene in TOPIC_SCENES:
    _lines = [_good(x) for x in _scene]
    if len(_lines) >= 2 and all(_lines):
        TOPIC_SCENE_LINES.append(_lines)


def _clean_unique(lines):
    seen = set()
    out = []
    for value in lines or ():
        text = _good(value)
        if not text:
            continue
        key = roster_deck.normalize(text)
        if key and key not in seen:
            seen.add(key)
            out.append(text)
    return out


def _clean_scenes(scenes):
    return _dedupe([sc for sc in ([_good(x) for x in s] for s in scenes or ())
                    if len(sc) >= 2 and all(sc)], key=lambda s: '|'.join(roster_deck.normalize(x) for x in s))


# 语料 v2 的主题分组。旧 TOPIC_SOLO 不删，按内容重归入新的长期配额。
_OLD_GUN_KEYS = ('bf1_smg', 'bf1_slrs', 'bf1_scout', 'bf1_support', 'bf1_shotgun_pistol')
_OLD_FAMOUS_KEYS = ('minecraft_play', 'minecraft_build', 'minecraft_survival',
                    'mods_create_tech', 'mods_adventure', 'mods_community',
                    'series_bf6', 'series_bf5', 'series_bf_older', 'bf1_series_vehicles')
_OLD_COMBAT_KEYS = ('bf1_maps_modes',)

BF1_GUN_SOLO_MORE = _clean_unique(MORE.BF1_GUN_SOLO_MORE)
FAMOUS_GAME_SOLO = _clean_unique(list(MORE.FAMOUS_GAME_SOLO))
FAMOUS_GAME_SCENES = _clean_scenes(MORE.FAMOUS_GAME_SCENES)
COMBAT_MISC_SOLO = _clean_unique(MORE.COMBAT_MISC_SOLO)
BANTER_SOLO_MORE = _clean_unique(MORE.BANTER_SOLO_MORE)
BANTER_DIALOGS_MORE = _clean_scenes(MORE.BANTER_DIALOGS_MORE)
PRO_SOLO_MORE = _clean_unique(MORE.PRO_SOLO_MORE)
PRO_DIALOGS_MORE = _clean_scenes(MORE.PRO_DIALOGS_MORE)

for _k in _OLD_GUN_KEYS:
    BF1_GUN_SOLO_MORE.extend(_good(x) for x in TOPIC_SOLO.get(_k, ()) if _good(x))
BF1_GUN_SOLO_MORE = _clean_unique(BF1_GUN_SOLO_MORE)

for _k in _OLD_FAMOUS_KEYS:
    FAMOUS_GAME_SOLO.extend(_good(x) for x in TOPIC_SOLO.get(_k, ()) if _good(x))
FAMOUS_GAME_SOLO = _clean_unique(FAMOUS_GAME_SOLO)

for _k in _OLD_COMBAT_KEYS:
    COMBAT_MISC_SOLO.extend(_good(x) for x in TOPIC_SOLO.get(_k, ()) if _good(x))
COMBAT_MISC_SOLO = _clean_unique(COMBAT_MISC_SOLO)

_used_topic_keys = set(_OLD_GUN_KEYS) | set(_OLD_FAMOUS_KEYS) | set(_OLD_COMBAT_KEYS)
DAILY_TOPIC_SOLO = _clean_unique([x for k, xs in TOPIC_SOLO.items()
                                 if k not in _used_topic_keys for x in xs])
DAILY_TOPIC_SOLO.extend(getattr(MORE, 'DAILY_SOLO_MORE', ()))
DAILY_TOPIC_SOLO = _clean_unique(DAILY_TOPIC_SOLO)

for _cal_key, _cal_lines in getattr(MORE, 'CALENDAR_MORE_SOLO', {}).items():
    if _cal_key in roster_calendar.SEASON_LINES:
        roster_calendar.SEASON_LINES[_cal_key].extend(_cal_lines)
    elif _cal_key in roster_calendar.EVENT_SOLO:
        roster_calendar.EVENT_SOLO[_cal_key].extend(_cal_lines)

# 旧 TOPIC_SCENES 按内容分桶；不能因为新主题重排就把这些现成对白丢掉。
_GUN_SCENE_WORDS = re.compile(r'SMG|Annihilator|RSC|M1907|狙击枪|SMLE|Martini|战地1的坦克|哪代战地|哪张战地')
_FAMOUS_SCENE_WORDS = re.compile(r'我的世界|MC|mod|光影|RLCraft|Mekanism|Create|战地[3456]|火影|番|Steam|游戏')
GUN_SCENES = _clean_scenes([s for s in TOPIC_SCENE_LINES if _GUN_SCENE_WORDS.search(' '.join(s))])
FAMOUS_GAME_SCENES = _clean_scenes(list(FAMOUS_GAME_SCENES) + [
    s for s in TOPIC_SCENE_LINES
    if _FAMOUS_SCENE_WORDS.search(' '.join(s)) and s not in GUN_SCENES
])
DAILY_TOPIC_SCENES = _clean_scenes([s for s in TOPIC_SCENE_LINES
                                    if s not in GUN_SCENES and s not in FAMOUS_GAME_SCENES])

BANTER_SOLO_MORE = _clean_unique(list(BANTER_SOLO_MORE) + [x for x in THUNDER_SOLO if _good(x)])
BANTER_DIALOGS_MORE = _clean_scenes(list(BANTER_DIALOGS_MORE) + [s for s in THUNDER_DIALOGS
                                                                 if len(s) >= 2])
BANTER_SCENES_ALL = _clean_scenes(list(BANTER_SCENES_ALL) + list(BANTER_DIALOGS_MORE))
BANTER_SCENES_TEAM = _dedupe([s for s in BANTER_SCENES_ALL if _nonad_ok(s)])

# 简单、平滑的长期主题配额。每100次普通发言计数与权重严格一致，顺序随机。
THEME_WEIGHTS = [
    ('bf1_guns', 18), ('tactical', 14), ('combat_misc', 8), ('calendar', 8),
    ('banter', 20), ('famous_games', 16), ('topics', 10), ('multilang', 3),
    ('offtopic', 3),
]
_QUOTA_STATE = {}


def reset_quota_state():
    _QUOTA_STATE.clear()
    for name, _weight in THEME_WEIGHTS:
        _QUOTA_STATE[name] = 0
    _QUOTA_STATE['last_theme'] = None

# Vehicle words are only allowed while the live vehicle probe has a fresh
# positive signal.  The default is conservative so importing this catalogue
# in a test or on a menu screen never leaks tank/plane chatter by accident.
_VEHICLE_RE = re.compile(
    r'载具|載具|坦克|装甲|裝甲|飞机|飛機|飞艇|飛艇|巨兽|巨獸|战车|戰車|'
    r'骑兵|騎兵|列车|列車|炮艇|砲艇|反坦克|防空炮|AA炮|aa炮|修车|修車|'
    r'上车|上車|下车|下車|开车|開車|驾驶|駕駛|飞行员|飛行員|战斗机|戰鬥機|'
    r'轰炸机|轟炸機|直升机|直升機|铁罐|鐵罐|铁皮车|鐵皮車|'
    r'\btank\b|\btanks\b|\bplane\b|\bplanes\b|a[eé]roplane|avion|tankı|機場|机场'
)
_vehicle_allowed = False


def set_vehicle_context(enabled):
    """Enable/disable vehicle vocabulary for the next catalogue picks."""
    global _vehicle_allowed
    _vehicle_allowed = bool(enabled)


def _flat_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return ' '.join(_flat_text(x) for x in value)
    if isinstance(value, dict):
        return str(value.get('text') or '')
    return str(value)


def vehicle_context_ok(value):
    if _vehicle_allowed:
        return True
    return not bool(_VEHICLE_RE.search(_flat_text(value)))

# ---------------- 多语言融合：文件自带的旧 LANG_SCENES/LSCENES + 中性外语句 ----------------
NEUTRAL_FOREIGN = {
    'en': [
        "this weather is insane", "my aim is sleeping today", "who ate my snacks",
        "one more match then bed", "my ping is dancing again", "coffee first, then war",
        "sorry, I sneezed and missed", "is it just me or is it laggy",
    ],
    'ru': [
        "погода сегодня безумная", "мой прицел сегодня спит", "кто съел мои снеки",
        "ещё один бой и спать", "пинг опять танцует", "сначала кофе, потом война",
        "я чихнул и промазал", "только у меня лагает",
    ],
    'ja': [
        "今日は天気がやばい", "眠くて狙えない", "お菓子誰か食べた？",
        "あと一回で寝る", "pingがまた暴れてる", "コーヒー飲んでから", "くしゃみで外した", "回線また重い？",
    ],
    'de': [
        "das Wetter ist verrückt", "mein Ziel schläft heute", "wer hat meine Snacks gegessen",
        "noch eine Runde dann Schluss", "mein Ping tanzt wieder", "erst Kaffee, dann Krieg",
        "ich hab geniest und verfehlt", "nur bei mir laggy",
    ],
    'fr': [
        "il fait un temps de fou", "ma visée dort aujourd'hui", "qui a mangé mes snacks",
        "encore une partie et au lit", "mon ping danse encore", "café d'abord, guerre ensuite",
        "j'ai éternué et raté", "c'est moi ou ça lag",
    ],
    'es': [
        "hace un tiempo loco hoy", "mi puntería está durmiendo", "quién se comió mis snacks",
        "una más y a dormir", "mi ping baila otra vez", "café primero, luego guerra",
        "estornudé y fallé", "me laggea o qué",
    ],
    'pt': [
        "o tempo está louco hoje", "minha mira está dormindo", "quem comeu meus lanches",
        "mais uma e vou dormir", "meu ping tá dançando", "café primeiro, guerra depois",
        "espirrei e errei", "só eu de lag?",
    ],
    'it': [
        "oggi il tempo è impazzito", "la mia mira dorme", "chi ha mangiato i miei snack",
        "un'altra partita e a letto", "il ping balla di nuovo", "prima caffè, poi guerra",
        "ho starnutito e mancato", "lagga solo a me?",
    ],
    'tr': [
        "bugün hava çıldırmış", "nişanım uyuyor", "atıştırmalıklarımı kim yedi",
        "bir maç daha sonra uyku", "ping yine dans ediyor", "önce kahve sonra savaş",
        "hapşırdım ve kaçırdım", "sadece bende mi lag var",
    ],
    'pl': [
        "pogoda dziś oszalała", "mój aim śpi", "kto zjadł moje przekąski",
        "jeszcze jedna runda i spać", "ping znowu tańczy", "najpierw kawa, potem wojna",
        "kichnąłem i spudłowałem", "tylko u mnie lagi",
    ],
    'ko': [
        "오늘 날씨 진짜 이상해", "오늘 에임이 잠들었네", "내 과자 누가 먹었어",
        "한 판만 더 하고 잘래", "핑이 또 춤춘다", "커피 먼저, 전쟁은 나중에",
        "재채기해서 빗나갔다", "나만 렉 걸리나",
    ],
}

_lang_all = {}
_lang_team = {}
for _lang, _items in getattr(SMART, 'LANG_SCENES', {}).items():
    _ls = []
    for _sc in _items:
        _lines = _scene_lines(_sc)
        if len(_lines) >= 2 and all(_good(x) for x in _lines):
            _ls.append(_lines)
    if _ls:
        _lang_all[_lang] = _ls

for _lang, _items in getattr(EXTRA, 'LSCENES', {}).items():
    try:
        for _sc in _items:
            _lines = _scene_lines(_sc)
            if len(_lines) >= 2 and all(_good(x) for x in _lines):
                _lang_all.setdefault(_lang, []).append(_lines)
    except Exception:
        pass

for _lang, _lines in NEUTRAL_FOREIGN.items():
    _ls = [_good(x) for x in _lines]
    _ls = [x for x in _ls if x]
    if _ls:
        _lang_team[_lang] = [ [_ls[i], _ls[i + 1]] for i in range(0, len(_ls) - 1, 2) ]
        _lang_all.setdefault(_lang, []).extend(_lang_team[_lang])

# ---------------- 高光时刻：30 秒疑惑，再 30 秒余波 ----------------
CONFUSED_DIALOGS = [
    [("ally", "这枪法……这是挂？"), ("enemy", "不是挂，是pro哥来了。"), ("ally", "pro哥个鬼，一群noob！")],
    [("ally", "刚才那一串是谁打的？"), ("enemy", "不知道，反正我倒了。"), ("ally", "这不对劲，绝对不对劲。")],
    [("enemy", "对面那个，是不是开了？"), ("ally", "不是，是pro哥来了。"), ("enemy", "行吧，一群noob，打不过。")],
    [("ally", "等等，他怎么知道我在哪？"), ("ally", "耳朵好还是透视？"), ("enemy", "你们菜就直说。"), ("ally", "急了急了。")],
    [("enemy", "这爆头率也太离谱了。"), ("enemy", "我举报了。"), ("ally", "随便查，pro哥不怕。")],
    [("ally", "刚才那波一打五？"), ("enemy", "那是人？"), ("ally", "不是人，是pro哥。"), ("enemy", "一群noob又开始吹了。")],
    [("ally", "我怀疑这局有挂。"), ("ally", "我也怀疑。"), ("enemy", "别怀疑了，是你们太菜。"), ("ally", "你再说一遍？")],
    [("enemy", "pro哥来了，快跑。"), ("ally", "跑什么？他又不是神。"), ("enemy", "刚才那个一打四的……"), ("ally", "当我没说。")],
    [("ally", "这是挂？"), ("ally", "不是。"), ("ally", "那是啥？"), ("enemy", "是你们的noob队友。")],
]

CONFUSED_SOLO = [
    "这是挂？不是，是pro哥来了。",
    "等等，刚才那枪是怎么中的？",
    "pro哥来了，一群noob！",
    "这局有鬼，绝对有鬼。",
    "谁去查查这家伙的战绩？",
    "刚才那一串爆头，是我眼花了吗？",
    "不对，这枪法有问题。",
    "我不信有人能这么准。",
    "V震天来了？",
    "这也能反杀？我人都看傻了。",
    "刚才那个一打四的……还是人吗。",
    "这反应速度，不像我这个段位的。",
    "别是开了吧？……算了，先打完再说。",
    "这群noob怎么全在送？",
    "pro哥，收下我的膝盖。",
    "刚才谁在说话？pro哥来了。",
    "好家伙，我眼睛都没跟上。",
    "我怀疑有人偷偷换了显卡。",
]

NOOB_TEMPLATES = [
    [
        ("ally", "@{victim} 你这战绩是在给对面发福利吗？noob。"),
        ("ally", "这局见你倒了好几次了，先别送，行吗？"),
    ],
    [
        ("ally", "@{victim} 又倒了？我都记住你名字了。"),
        ("enemy", "对面那个 {victim} 是noob吧？谢谢送分。"),
    ],
    [
        ("ally", "{victim}，菜就多练，别硬上。"),
        ("ally", "noob，说的就是你。别急着破防。"),
    ],
    [
        ("enemy", "@{victim} 又来了，noob送分童子。"),
        ("ally", "别点名了，他也要面子……虽然确实菜。"),
    ],
    [
        ("ally", "@{victim} 的KD惨不忍睹，noob实锤。"),
        ("ally", "要不先看看回放，学学怎么开枪？"),
    ],
    [
        ("enemy", "你们队 {victim} 是来凑人数的吗？纯noob。"),
        ("ally", "@{victim} 被对面上嘴脸了，争点气啊。"),
    ],
]


def _recent_set(recent_texts):
    return set(str(x) for x in (recent_texts or ()))


def _pick_from(rng, scenes, recent=(), ignore_vehicle=False, scope=None, allow_recycle=False):
    scenes = list(scenes or [])
    if not _vehicle_allowed and not ignore_vehicle:
        scenes = [s for s in scenes if vehicle_context_ok(s)]
    if not scenes:
        return None
    return roster_deck.choose_script(rng, scenes, recent, scope=scope,
                                     allow_recycle=allow_recycle)


def _same_team(lines, rng):
    token = 'ally' if rng.random() < 0.68 else 'enemy'
    return [(token, t) for t in lines]


def _cross(pair, rng):
    a, b = pair
    return [('ally', a), ('enemy', b)] if rng.random() < 0.75 else [('enemy', a), ('ally', b)]


def _weighted_theme(rng):
    """Smooth weighted round-robin: exact long-run theme ratios, randomized ties."""
    if not _QUOTA_STATE:
        reset_quota_state()
    names = []
    for name, weight in THEME_WEIGHTS:
        _QUOTA_STATE[name] = int(_QUOTA_STATE.get(name, 0)) + int(weight)
        names.append(name)
    top = max(_QUOTA_STATE[name] for name in names)
    tied = [name for name in names if _QUOTA_STATE[name] == top]
    if len(tied) > 1 and _QUOTA_STATE.get('last_theme') in tied:
        tied.remove(_QUOTA_STATE['last_theme'])
    name = rng.choice(tied)
    total_weight = sum(int(weight) for _name, weight in THEME_WEIGHTS)
    _QUOTA_STATE[name] -= total_weight
    # 选中的主题此轮净额 = 原累加值 + 自身权重 - 总权重；
    # 其它主题保留累加权重，下一次继续参与竞争。
    _QUOTA_STATE['last_theme'] = name
    return name


def choose_theme(rng):
    """Public wrapper used by the overlay scheduler."""
    return _weighted_theme(rng)


def _solo_reply(rng, text, same_team_chance=0.72):
    token = 'ally' if rng.random() < same_team_chance else 'enemy'
    return [(token, text)]


def _catalog_for_theme(theme, mode_kind, rng, recent, available_langs,
                       allow_recycle=False):
    """Return (lines, lang_code) or None."""
    team_mode = (mode_kind != 'ad')
    if theme == 'bf1_guns':
        # 枪械讨论是玩家话题；但坦克/飞机驾驶类句子仍须遵守实时载具开关，
        # 不能因为“枪械主题被借来补位”就在没有载具语境时误说开坦克。
        if GUN_SCENES and rng.random() < 0.16:
            sc = _pick_from(rng, GUN_SCENES, recent, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        text = _pick_from(rng, BF1_GUN_SOLO_MORE, recent, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text), None
        return None
    if theme == 'combat_misc':
        text = _pick_from(rng, COMBAT_MISC_SOLO, recent, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text), None
        return None
    if theme == 'calendar':
        buckets = roster_calendar.active_buckets()
        active = [b for b in buckets if b.get('kind') in ('event', 'term')]
        special = [b for b in active if b.get('kind') == 'event']
        pick_from = special or active
        bucket = rng.choice(pick_from) if pick_from else next(
            (b for b in buckets if b.get('kind') == 'season'), None)
        if not bucket:
            return None
        solos, scenes = roster_calendar.pool_for(bucket)
        # 使用全局牌库去重（scope=None），避免同一句话在不同主题/日期池间重复。
        if scenes and rng.random() < 0.32:
            sc = _pick_from(rng, scenes, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        text = _pick_from(rng, solos, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text), None
        return None
    if theme == 'famous_games':
        if FAMOUS_GAME_SCENES and rng.random() < 0.34:
            sc = _pick_from(rng, FAMOUS_GAME_SCENES, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        text = _pick_from(rng, FAMOUS_GAME_SOLO, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text), None
        return None
    if theme == 'topics':
        # 吃喝作息、学习工作、设备娱乐等日常；旧 TOPIC_SOLO 的其他分类仍在别处使用。
        if DAILY_TOPIC_SCENES and rng.random() < 0.40:
            sc = _pick_from(rng, DAILY_TOPIC_SCENES, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        text = _pick_from(rng, DAILY_TOPIC_SOLO, recent, ignore_vehicle=True, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text), None
        return None
    if theme == 'tactical':
        if team_mode:
            if rng.random() < 0.46:
                hot = rng.random() < 0.5
                sc = _pick_from(rng, TEAM_HOT_DIALOGS if hot else TEAM_COMM_DIALOGS, recent, allow_recycle=allow_recycle)
                if not sc:
                    sc = _pick_from(rng, TEAM_COMM_DIALOGS, recent, allow_recycle=allow_recycle)
                if sc:
                    return _same_team(sc, rng), None
            hot = rng.random() < 0.5
            text = _pick_from(rng, TEAM_HOT_SOLO if hot else TEAM_COMM_SOLO, recent, allow_recycle=allow_recycle)
            if not text:
                text = _pick_from(rng, TEAM_COMM_SOLO, recent, allow_recycle=allow_recycle)
            if text:
                return [(_same_team([text], rng)[0][0], text)], None
            return None
        # 攻防模式下部分战术对话由 roster_chat 负责角色分工；
        # 这里给不区分角色的通用报点/配合，token 仍是 ally/enemy。
        if rng.random() < 0.35:
            sc = _pick_from(rng, TEAM_COMM_DIALOGS, recent, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        text = _pick_from(rng, TEAM_COMM_SOLO, recent, allow_recycle=allow_recycle)
        if text:
            return [('ally', text)], None
        return None
    if theme == 'banter':
        # 损友互怼：优先使用本轮的扩充池，保持口语、短促、不碰重辱骂。
        if rng.random() < 0.48:
            roasts = (BANTER_DIALOGS_MORE if not team_mode else
                      [s for s in BANTER_DIALOGS_MORE if _nonad_ok(s)])
            sc = _pick_from(rng, roasts, recent, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        solos = BANTER_SOLO_MORE if not team_mode else \
            [x for x in BANTER_SOLO_MORE if not _NONAD.search(x)]
        text = _pick_from(rng, solos, recent, allow_recycle=allow_recycle)
        if text:
            return _solo_reply(rng, text, 0.74), None
        # 真正的兜底才轮到旧版生活对白。
        pool = BANTER_SCENES_TEAM if team_mode else BANTER_SCENES_ALL
        sc = _pick_from(rng, pool, recent, allow_recycle=allow_recycle)
        if sc:
            return _same_team(sc, rng), None
        return None
    if theme == 'thunder':
        if rng.random() < 0.38:
            sc = _pick_from(rng, THUNDER_DIALOGS, recent, allow_recycle=allow_recycle)
            if sc:
                return _same_team(sc, rng), None
        # 旧版互怼对子：甲说给乙，乙回一下
        pairs = []
        for p in list(getattr(SMART, 'CROSS', [])) + list(getattr(SMART, 'CROSS_MORE', [])):
            try:
                a, b = _good(p[0]), _good(p[1])
            except Exception:
                continue
            if a and b and (not team_mode or (not _NONAD.search(a) and not _NONAD.search(b))):
                pairs.append((a, b))
        if pairs and rng.random() < 0.55:
            pair = _pick_from(rng, pairs, recent, allow_recycle=allow_recycle)
            if pair:
                return _cross(pair, rng), None
        pool = [x for x in THUNDER_SOLO if not (team_mode and _NONAD.search(x))]
        text = _pick_from(rng, pool, recent, allow_recycle=allow_recycle)
        if text:
            return [('ally' if rng.random() < 0.72 else 'enemy', text)], None
        return None
    if theme == 'offtopic':
        sc = _pick_from(rng, OFFTOPIC_SCENES, recent, allow_recycle=allow_recycle)
        if sc:
            return _same_team(sc, rng), None
        return None
    if theme == 'multilang':
        langs = list(available_langs or []) or list(NEUTRAL_FOREIGN)
        if team_mode:
            langs = [l for l in langs if l in _lang_team]
            poolmap = _lang_team
        else:
            poolmap = _lang_all
        langs = [l for l in langs if poolmap.get(l)]
        if not langs:
            return None
        lang = rng.choice(langs)
        sc = _pick_from(rng, poolmap[lang], recent, allow_recycle=allow_recycle)
        if sc:
            return _same_team(sc, rng), lang
        return None
    return None


def pick_mood_script(rng, weak_token, strong_token, mode_kind, recent_texts=()):
    """一句贴着一方被压着打的士气氛围；只让真实的弱势/优势方开口。"""
    if not weak_token or not strong_token or weak_token == strong_token:
        return None
    recent = _recent_set(recent_texts)
    weak_pool = list(MOOD_WEAK_SOLO)
    strong_pool = list(MOOD_STRONG_SOLO)
    if mode_kind != 'ad':
        weak_pool = [t for t in weak_pool if _nonad_ok([t])]
        strong_pool = [t for t in strong_pool if _nonad_ok([t])]
    # 只实际抽一方，不先抽两边再扔掉一边——被扔掉的内容不应被记为已用。
    sides = [('strong', strong_token, strong_pool), ('weak', weak_token, weak_pool)]
    if rng.random() < 0.45:
        sides.reverse()
    for _, token, pool in sides:
        text = _pick_from(rng, pool, recent)
        if text:
            return [(token, text)]
    return None


def pick_script(rng, mode_kind, recent_texts=(), available_langs=None, forced_theme=None):
    """Pick one script. 普通抽取按长期配额选主题；池耗尽时由 LRU 牌库轮换。"""
    recent = list(recent_texts or ())
    if forced_theme:
        themes = [forced_theme]
    else:
        themes = [_weighted_theme(rng)]
    # 选中的主题若因语言/过滤条件无可用条目，允许借其它主题补位，但不额外消耗配额。
    for name, _weight in THEME_WEIGHTS:
        if name not in themes:
            themes.append(name)
    # 第一轮只拿从未说过的句子；选中的主题池用完后先向其它仍有新料的主题借，
    # 这样不会因为某个小池子先用完就提前重播旧句。只有全语料都没新句时，
    # 第二轮才让牌库按最久未用（LRU）轮换。
    for allow_recycle in (False, True):
        for theme in themes:
            if not theme:
                continue
            res = _catalog_for_theme(theme, mode_kind, rng, recent,
                                     available_langs, allow_recycle=allow_recycle)
            if res and res[0]:
                lines, lang = res
                return {'theme': theme, 'lines': lines, 'lang': lang}
        # 通用池同样先找未用句，最后才进入全局 LRU。
        fallback = _pick_from(rng, COMBAT_MISC_SOLO, recent,
                              allow_recycle=allow_recycle)
        if not fallback:
            fallback = _pick_from(rng, BF1_GUN_SOLO_MORE, recent,
                                  allow_recycle=allow_recycle)
        if fallback:
            return {'theme': 'fallback', 'lines': _solo_reply(rng, fallback), 'lang': None}
    return None


def pick_hype_script(rng, single=False, recent_texts=()):
    recent = list(recent_texts or ())
    # 旧 PRO_REACTION_DIALOGS 已是 (角色token, 文本) 对；新增 PRO_DIALOGS_MORE
    # 是更口语的纯 PRO 场景（若干句），调度前统一补上同一队伍的角色 token。
    dialogs = [sc for sc in PRO_REACTION_DIALOGS if vehicle_context_ok(sc)]
    dialogs += [_same_team(sc, rng) for sc in PRO_DIALOGS_MORE
                if vehicle_context_ok(sc)]
    if not single and dialogs and rng.random() < 0.62:
        sc = roster_deck.choose_script(rng, dialogs, recent, allow_recycle=True)
        if sc:
            return [(str(tok), str(txt)) for tok, txt in sc]
    solos = [t for t in list(PRO_REACTION_SOLO) + list(PRO_SOLO_MORE)
             if vehicle_context_ok(t)]
    text = roster_deck.choose_script(rng, solos, recent, allow_recycle=True)
    if not text:
        return None
    return [('ally' if rng.random() < 0.72 else 'enemy', text)]


def pick_noob_script(rng, victim, recent_texts=()):
    recent = list(recent_texts or ())
    allowed = [sc for sc in NOOB_TEMPLATES if vehicle_context_ok(sc)]
    def rendered(item):
        return [txt.format(victim=victim) for _, txt in item]

    sc = roster_deck.choose_script(rng, allowed, recent, canonical=rendered)
    if not sc:
        return None
    return [(tok, txt.format(victim=victim)) for tok, txt in sc]
