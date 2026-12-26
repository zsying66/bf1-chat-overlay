# -*- coding: utf-8 -*-
"""离线日期语境：四季、二十四节气、节日与常见活动时段。

不访问网络，不预测具体天气，不宣称任何实时新闻。日期按玩家常用时区
UTC+8 计算；牌库使用独立 scope，同一个节日来年仍有新鲜感。
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

CN_TZ = timezone(timedelta(hours=8))

SEASON_LABEL = {'spring': '春天', 'summer': '夏天', 'autumn': '秋天', 'winter': '冬天'}

SEASON_LINES = {
    'spring': [
        "开春了还冷飕飕的，我这手都还没解冻。",
        "春天一到，楼下天天有人装修，耳机都压不住。",
        "又到换季的时候了，昨天羽绒服今天卫衣。",
        "外面太阳挺好，我在屋里打战地，多少有点辜负春天。",
        "春天这风一吹，困得我瞄都瞄不准。",
        "最近花粉过敏的兄弟还好吗，我喷嚏打得比枪还响。",
        "春天了，宿舍被子还没晒，感觉人都潮了。",
        "春天不出去玩吧可惜，出去玩吧又舍不得这局。",
        "这几天气温忽上忽下，出门都不知道穿啥。",
        "春天的雨也太黏糊了，鞋晾了两天还湿。",
    ],
    'summer': [
        "热死了，空调开到二十度我才活过来。",
        "夏天打游戏最怕什么？手心出汗枪都握不住。",
        "这天气一出门就像进蒸笼，还是屋里开着空调舒服。",
        "冰西瓜和冰可乐我都想要，谁去拿一下。",
        "夏天停电真是要命，刚打到一半汗都下来了。",
        "外面知了叫得比我耳机音量还大。",
        "夏天衣服干得贼快，就是人一秒都不想动。",
        "刚从外面回来，我感觉自己快化了。",
        "这大热天吃火锅是真勇士，空调还得开最大。",
        "晚上稍微凉快点，我才有力气爬起来开游戏。",
    ],
    'autumn': [
        "入秋了，风一吹还挺舒服，就是早晚凉。",
        "秋天的第一杯奶茶，谁请客？",
        "最近这天气穿外套嫌热，不穿又冷，主打一个纠结。",
        "秋天外面的落叶看着挺好看，可惜北京一刮风全是灰。",
        "一入秋我就开始犯困，是不是该贴秋膘了。",
        "秋天适合出去走走，但我选择在战地里过。",
        "这早晚温差也太大了吧，早上出门冻得我直哆嗦。",
        "秋天也太干了，嘴都起皮了，水杯放哪了。",
        "最近空气里有股烤红薯味，闻饿了。",
        "秋高气爽说得没错，就是天一下黑得早了。",
    ],
    'winter': [
        "一出门手都冻僵了，回来握鼠标像握冰块。",
        "今天也太冷了，被窝以外的地方都是远方。",
        "冬天打游戏手冷脚冷，暖宝宝都快贴屏幕上了。",
        "冬天起床真的靠毅力，我就是被这局吊起来的。",
        "这天气来碗热汤面，比啥都强。",
        "冬天窗玻璃全是雾，我连外面天黑没都看不清。",
        "冷得我打字都慢了，别说操作了。",
        "大家都穿秋裤了没，别冻着了才想起来找。",
        "冬天最适合窝在屋里打游戏，被窝一裹谁也不爱。",
        "今天风好大，刚从外面回来脸都吹麻了。",
        "好家伙，洗个手回来手差点冻得抬不起来。",
        "冬天就适合整点热乎的，火锅汤面饺子轮着来。",
    ],
}

SOLAR_TERM_LABEL = {
    'xiaohan': '小寒', 'dahan': '大寒', 'lichun': '立春', 'yushui': '雨水',
    'jingzhe': '惊蛰', 'chunfen': '春分', 'qingming': '清明', 'guyu': '谷雨',
    'lixia': '立夏', 'xiaoman': '小满', 'mangzhong': '芒种', 'xiazhi': '夏至',
    'xiaoshu': '小暑', 'dashu': '大暑', 'liqiu': '立秋', 'chushu': '处暑',
    'bailu': '白露', 'qiufen': '秋分', 'hanlu': '寒露', 'shuangjiang': '霜降',
    'lidong': '立冬', 'xiaoxue': '小雪', 'daxue': '大雪', 'dongzhi': '冬至',
}

# (月, 日) 为常见公历位置；命中窗口给前后一天，避免不同年份±1天差异。
SOLAR_TERMS = {
    'xiaohan': (1, 5), 'dahan': (1, 20), 'lichun': (2, 4), 'yushui': (2, 19),
    'jingzhe': (3, 5), 'chunfen': (3, 20), 'qingming': (4, 5), 'guyu': (4, 20),
    'lixia': (5, 5), 'xiaoman': (5, 21), 'mangzhong': (6, 6), 'xiazhi': (6, 21),
    'xiaoshu': (7, 7), 'dashu': (7, 23), 'liqiu': (8, 7), 'chushu': (8, 23),
    'bailu': (9, 8), 'qiufen': (9, 23), 'hanlu': (10, 8), 'shuangjiang': (10, 23),
    'lidong': (11, 7), 'xiaoxue': (11, 22), 'daxue': (12, 7), 'dongzhi': (12, 22),
}

SOLAR_TERM_LINES = {
    'xiaohan': ["小寒了，这风刮脸上跟刀子似的。", "都小寒了，还没下雪，冬天你到底行不行。"],
    'dahan': ["大寒果然名不虚传，出门五分钟冻透。", "大寒都到了，春节还远吗。"],
    'lichun': ["今天立春了，虽然外面还是冷得像冬天。", "立春吃点什么？春卷还是就算了，外卖点份热的。"],
    'yushui': ["雨水一到，这天还真阴沉沉的。", "雨水节气了，出门记得带伞，别淋成落汤鸡。"],
    'jingzhe': ["惊蛰了，虫子都醒了，我还在犯春困。", "惊蛰这名字听着就很有气势，结果我还在躺。"],
    'chunfen': ["春分了，白天开始变长，终于不用摸黑回家。", "春分到了，昼夜平分，我的准度什么时候也平分一下。"],
    'qingming': ["又到清明了，天气时好时坏，大家出门注意点。", "清明这几天路上车多，出门别光顾着赶路。"],
    'guyu': ["谷雨了，春天最后一个节气，雨还挺应景。", "谷雨这雨下得，衣服都不知道啥时候能干。"],
    'lixia': ["立夏了，短袖可以安排上了。", "立夏一过天气就横起来了，空调该洗了吧。"],
    'xiaoman': ["小满小满，小得盈满，听着挺佛系的节气。", "今天小满，名字挺舒服，天气开始闷了。"],
    'mangzhong': ["芒种一到，夏天真的忙起来了。", "芒种这名字就带劲，忙归忙，饭得好好吃。"],
    'xiazhi': ["夏至了，今天白天最长，可以多打两把。", "夏至到了，真正的热天还在后头呢。"],
    'xiaoshu': ["小暑这就开始上强度了，今天汗就没停过。", "小暑不是大暑，已经热得我不想出门了。"],
    'dashu': ["大暑这天气，命都是空调给的。", "大暑了哥们，能约出来的都是过命交情。"],
    'liqiu': ["今天立秋，虽然外面还是热得像夏天。", "立秋了，第一杯秋天的奶茶有人请吗。"],
    'chushu': ["处暑了，暑气该退了吧，别嘴硬了。", "处暑一到，早晚总算没那么黏糊了。"],
    'bailu': ["白露了，早晚凉，出门记得加件衣服。", "白露节气，露水都出来了，我这鼻炎也出来了。"],
    'qiufen': ["秋分了，白天又要开始变短了。", "秋分这天昼夜一样长，讲究一个公平。"],
    'hanlu': ["寒露到了，早上出门明显凉了。", "寒露一过，光脚踩地板已经开始要命了。"],
    'shuangjiang': ["霜降了，这早晚温差真不是闹着玩的。", "霜降吃柿子？吃不吃都行，记得别着凉。"],
    'lidong': ["立冬了，冬天从今天开始营业。", "立冬吃饺子还是喝羊汤？南北大战又要开始了。"],
    'xiaoxue': ["小雪了，虽然我们这边不一定下，但冷是认真的。", "小雪节气一过，就盼着今冬第一场雪了。"],
    'daxue': ["大雪节气了，窗外倒是没雪，风是真的冷。", "大雪到了，真想有一场能踩出脚印的雪。"],
    'dongzhi': ["冬至了，今天可得吃顿饺子，别冻耳朵。", "冬至快乐，北方饺子南方汤圆，你们吃啥？", "冬至白天最短，晚上最适合多打一把。"],
}

EVENT_LABEL = {}

# 固定公历节日/活动：(id, 月, 日, 节前天, 节后天)
FIXED_EVENTS = [
    ('newyear', 1, 1, 1, 1), ('valentine', 2, 14, 1, 1),
    ('womensday', 3, 8, 0, 0), ('qingming', 4, 5, 1, 2),
    ('mayday', 5, 1, 1, 4), ('youthday', 5, 4, 0, 0),
    ('children', 6, 1, 1, 1), ('gaokao', 6, 7, 3, 1),
    ('shopping618', 6, 18, 3, 1), ('summer_sale', 6, 28, 2, 8),
    ('teachersday', 9, 10, 1, 0), ('nationalday', 10, 1, 1, 6),
    ('singles1111', 11, 11, 4, 1), ('shuang12', 12, 12, 3, 1),
    ('christmas', 12, 25, 2, 0), ('winter_sale', 12, 22, 4, 6),
    ('tga_season', 12, 10, 8, 3),
]
EVENT_LABEL.update({
    'newyear': '元旦', 'valentine': '情人节', 'womensday': '妇女节',
    'qingming': '清明', 'mayday': '五一', 'youthday': '青年节',
    'children': '儿童节', 'gaokao': '高考', 'shopping618': '618',
    'summer_sale': '夏促季', 'teachersday': '教师节', 'nationalday': '国庆',
    'singles1111': '双11', 'shuang12': '双12', 'christmas': '圣诞节与平安夜',
    'winter_sale': '冬促季', 'tga_season': '年底游戏大奖讨论季',
})

# 跨月或跨年的活动区间：(id, (开始月,日), (结束月,日))
RANGE_EVENTS = [
    ('newyear_countdown', (12, 29), (1, 2)),
    ('winter_break', (1, 10), (2, 20)),
    ('spring_semester', (2, 20), (3, 5)),
    ('spring_outing', (3, 15), (4, 20)),
    ('summer_break', (7, 1), (8, 25)),
    ('back_to_school', (8, 22), (9, 12)),
    ('esports_season', (9, 15), (11, 12)),
    ('halloween', (10, 26), (11, 2)),
]
EVENT_LABEL.update({
    'newyear_countdown': '跨年', 'winter_break': '寒假', 'spring_semester': '春季开学',
    'spring_outing': '春游季', 'summer_break': '暑假', 'back_to_school': '开学季',
    'esports_season': '电竞赛事季', 'halloween': '万圣节', 'christmas_eve': '平安夜',
})

# 农历节日（2024–2030 常用节表）
LUNAR_DATES = {
    2024: {'chunjie': (2, 10), 'yuanxiao': (2, 24), 'duanwu': (6, 10), 'qixi': (8, 10), 'zhongqiu': (9, 17)},
    2025: {'chunjie': (1, 29), 'yuanxiao': (2, 12), 'duanwu': (5, 31), 'qixi': (8, 29), 'zhongqiu': (10, 6)},
    2026: {'chunjie': (2, 17), 'yuanxiao': (3, 3), 'duanwu': (6, 19), 'qixi': (8, 19), 'zhongqiu': (9, 25)},
    2027: {'chunjie': (2, 6), 'yuanxiao': (2, 20), 'duanwu': (6, 9), 'qixi': (8, 8), 'zhongqiu': (9, 15)},
    2028: {'chunjie': (1, 26), 'yuanxiao': (2, 11), 'duanwu': (5, 28), 'qixi': (8, 26), 'zhongqiu': (10, 3)},
    2029: {'chunjie': (2, 13), 'yuanxiao': (2, 27), 'duanwu': (6, 16), 'qixi': (8, 16), 'zhongqiu': (9, 22)},
    2030: {'chunjie': (2, 3), 'yuanxiao': (2, 17), 'duanwu': (6, 5), 'qixi': (8, 5), 'zhongqiu': (9, 12)},
}
EVENT_LABEL.update({'chunjie': '春节', 'yuanxiao': '元宵节', 'duanwu': '端午节', 'qixi': '七夕', 'zhongqiu': '中秋节', 'chuxi': '除夕'})
# 农历节日窗口：(id, 节前天, 节后天)
LUNAR_WINDOWS = [('chuxi', 0, 0), ('chunjie', 3, 5), ('yuanxiao', 1, 1),
                 ('duanwu', 2, 1), ('qixi', 1, 1), ('zhongqiu', 2, 1)]

EVENT_SOLO = {
    'newyear': ["元旦快乐，新的一年继续猛猛上分。", "都元旦了，昨天立的flag还在吗。", "新年第一天，先打几把战地开个好头。"],
    'newyear_countdown': ["新的一年快到了，你们今晚熬不熬？", "跨年有人一起吗，不会都在家打游戏吧。", "元旦倒计时了，这一年过得也太快了。", "跨年记得许个愿，万一明年就上大分了呢。"],
    'valentine': ["今天情人节，不会还在战地里过吧。", "情人节了，有对象的吱一声，让我们羡慕羡慕。", "今天别问我为啥还在打游戏，问就是热爱。"],
    'womensday': ["今天妇女节，记得给家里的女神说声辛苦了。", "妇女节快乐，祝各位女玩家天天开心。"],
    'qingming': ["清明放假了，出门走走也别忘了回来开黑。", "清明这几天细雨绵绵的，衣服又不干了。"],
    'mayday': ["五一到了，哥们你们是出去玩还是继续打游戏？", "劳动节快乐，劳动人民今天必须歇一歇。", "五一到处都是人，我选择在家打战地。", "今天劳动节，我劳动了一上午，下午必须开两把。"],
    'youthday': ["青年节，祝大家心态永远年轻，别动不动就喊老了。"],
    'children': ["儿童节快乐，谁还不是个宝宝了。", "今天儿童节，打游戏不算幼稚吧。", "六一了，小时候的零食你们还记得几个？"],
    'gaokao': ["又到高考季了，家里有考生的都加油啊。", "高考的兄弟们稳住，别紧张，正常发挥就行。", "高考这几天就别劝人开黑了，让考生好好休息。"],
    'shopping618': ["618都付定金了吗，我购物车比战绩还惨。", "618别光顾着剁手，记得给电脑清清灰。", "又到618了，你们有啥必买的吗推荐一下。"],
    'summer_sale': ["最近到夏促季了，愿望单又该清一清了。", "夏促又来了，买之前问自己一句：你上次买的玩了吗。", "夏促别盲目入，先看看好评率再下手。"],
    'teachersday': ["教师节了，给还记得的老师发条消息吧。", "祝老师们节日快乐，以前上课讲话的我现在知道错了。"],
    'nationalday': ["国庆快乐！你们假期堵在路上没有？", "国庆七天，我准备宅家把游戏打完。", "又到国庆了，高速堵成停车场，还好我没出门。", "国庆出去玩的注意安全，回来再开黑。"],
    'halloween': ["万圣节了，不给糖就捣蛋，给糖也不行，照样打你。", "又到万圣节了，满大街都是小幽灵，挺可爱。", "万圣节有谁cos什么了吗，我cos一个菜鸡玩家。"],
    'singles1111': ["双11了，你们购物车清空没？", "双11都别熬夜抢东西了，明早起来照样打折。", "又是双11，我本来只想买包纸，结果买了一车。", "双11一个人过？来打战地，保证你忙到没空想。"],
    'shuang12': ["双12又来了，钱包缓过来了吗。", "双12了，这波是最后一把剁手机会。", "双12你们还买吗，我购物车已经不敢打开了。"],
    'christmas_eve': ["平安夜快乐，今晚不会还在战地里吧？", "今天平安夜，吃点好的，记得给朋友说声平安。", "平安夜还泡在游戏里，哥们你是真热爱啊。", "平安夜外面肯定挤，我就在家打游戏了。", "平安夜快乐，吃个苹果图个平安。"],
    'christmas': ["圣诞快乐！今天有没有收到礼物啊。", "圣诞节还在开黑，这才是真爱粉。", "圣诞快乐兄弟们，希望明年还能一起打。"],
    'winter_sale': ["最近冬促季，愿望单里的老游戏可以看看了。", "冬促来了，别光买不玩，库里的还没清呢。", "冬促季又到了，今年的钱包保得住吗。"],
    'tga_season': ["年底了，今年年度游戏你们看好谁？", "又到讨论年度游戏的季节了，你们心里的最佳是谁？", "年底游戏圈真热闹，感觉比比赛还好看。"],
    'winter_break': ["寒假到了，终于能睡到自然醒了。", "寒假开始了，学生党这不得通宵开黑？", "放假了也别天天窝着，偶尔出去晒晒太阳。"],
    'spring_semester': ["开学了，宿舍网速还跟得上吗。", "新学期新气象，希望这学期别挂科。", "又开学了，突然有点怀念寒假的被窝。"],
    'spring_outing': ["最近天气转暖，适合出去走走，你们周末去哪了？", "又到春游季了，有没有推荐踏青的地方。", "春风一吹就想出门，可是游戏还没打完。"],
    'summer_break': ["暑假来了，这不得一天十把安排上。", "暑假到了，外面太热，在家打游戏最舒服。", "学生党放暑假了，真羡慕你们有时间。"],
    'back_to_school': ["又要开学了，作业都写完了吗。", "开学季，宿舍网又该卡了吧。", "开学了同学们，游戏可以打，觉也得睡。"],
    'esports_season': ["最近比赛看得好过瘾，你们支持哪队？", "又到电竞赛事季，熬夜看比赛的又要多了。", "比赛日的朋友圈全是比分，比游戏里还热闹。"],
    'chunjie': ["春节快乐！年味都飘到游戏里来了。", "过年了，亲戚问我对象没，我说我对象会开枪。", "春节了，先放下游戏陪家里人吃顿饭。", "新年好呀，红包抢到多少了？", "过年串门比打一整天游戏还累。"],
    'yuanxiao': ["元宵节快乐，汤圆吃芝麻的还是花生的？", "元宵节了，年就算过完了，有点舍不得。", "今晚吃汤圆，别光顾着打游戏煮糊了。"],
    'duanwu': ["端午安康，粽子是咸的还是甜的，来战一场。", "今天端午节，你们家那边包粽子吗？", "端午放假了，吃个粽子再接着打。"],
    'qixi': ["今天七夕，有对象的去约会，没对象的来开黑。", "七夕快乐，我就想知道今天游戏里情侣多不多。", "又到七夕了，不会有人还在打游戏吧？哦是我。"],
    'zhongqiu': ["中秋快乐，今晚记得抬头看看月亮。", "中秋节了，你那边能看到月亮吗？", "中秋团圆，打游戏也要记得陪家人吃月饼。", "中秋放假，月饼吃多了有点腻，来两把游戏消消食。"],
    'chuxi': ["除夕快乐！今晚的年夜饭香不香？", "过年啦，三十儿晚上准备守岁吗？", "除夕了，打完这把真得去吃年夜饭了。"],
}

EVENT_SCENES = {
    'newyear_countdown': [["跨年怎么过？", "打游戏跨，省钱又热闹。", "行，那十二点记得说新年快乐。"]],
    'christmas_eve': [["今天平安夜，你吃苹果了吗？", "吃了，差点拿鼠标当苹果啃。", "行吧，那你确实需要补充一下。"]],
    'chunjie': [["新年快乐，红包拿来。", "红包没有，祝福要不要？", "要，多来几句。"], ["过年家里老问啥时候结婚。", "你就说在游戏里有对象。", "那也不行啊。"]],
    'mayday': [["五一去哪玩？", "床上五日游。", "挺好，还省路费。"]],
    'summer_break': [["暑假你天天在家打游戏不怕挨骂吗？", "怕，所以我戴耳机。", "掩耳盗铃是吧。"]],
    'zhongqiu': [["中秋你那边月亮圆吗？", "没看，我在看准星。", "行，月亮哪有敌人好看。"]],
    'winter_break': [["寒假计划好了没？", "前三天补觉，后面天天开黑。", "这也太健康了。"]],
    'halloween': [["万圣节给我点糖。", "没有糖，只有一发子弹。", "那不给了，谢谢。"]],
    'gaokao': [["高考的兄弟加油，别紧张。", "我当年就是太紧张，第一题看错了。", "你最后不也考上了吗。", "那确实，所以别怕。"]],
    'winter_sale': [["冬促你买了吗？", "买了，但没玩。", "那你为何买？", "因为便宜啊。"]],
}


def _safe_date(y, m, d):
    try:
        return date(y, m, d)
    except Exception:
        return None


def _range_hit(day, start_md, end_md):
    sm, sd = start_md
    em, ed = end_md
    for y in (day.year - 1, day.year, day.year + 1):
        a = _safe_date(y, sm, sd)
        b = _safe_date(y, em, ed)
        if a and b and b < a:
            b = _safe_date(y + 1, em, ed)
        if a and b and a <= day <= b:
            return max(a, b) if False else a
    return None


def _event_year(day, start):
    if start.month == 12 and day.month in (1, 2):
        return day.year - 1
    return day.year


def season_of(day):
    m = day.month
    if 3 <= m <= 5:
        return 'spring'
    if 6 <= m <= 8:
        return 'summer'
    if 9 <= m <= 11:
        return 'autumn'
    return 'winter'


def season_scope(day):
    sy = day.year - 1 if day.month <= 2 else day.year
    return 'season:%s:%s' % (season_of(day), sy)


def active_buckets(day=None):
    """Return ordered date contexts with their own deck scopes."""
    if day is None:
        day = datetime.now(CN_TZ).date()
    elif isinstance(day, datetime):
        day = day.date()
    out = []
    for name in ('christmas_eve',):
        if day.month == 12 and day.day == 24:
            out.append({'kind': 'event', 'id': name, 'label': EVENT_LABEL[name],
                        'scope': 'event:%s:%s' % (name, day.year)})
    for name, m, d, before, after in FIXED_EVENTS:
        for y in (day.year - 1, day.year, day.year + 1):
            at = _safe_date(y, m, d)
            if at and -before <= (day - at).days <= after:
                out.append({'kind': 'event', 'id': name, 'label': EVENT_LABEL[name],
                            'scope': 'event:%s:%s' % (name, at.year)})
    for name, start, end in RANGE_EVENTS:
        at = _range_hit(day, start, end)
        if at:
            out.append({'kind': 'event', 'id': name, 'label': EVENT_LABEL[name],
                        'scope': 'event:%s:%s' % (name, at.year)})
    for name, (m, d) in SOLAR_TERMS.items():
        for y in (day.year - 1, day.year, day.year + 1):
            at = _safe_date(y, m, d)
            if at and abs((day - at).days) <= 1:
                out.append({'kind': 'term', 'id': name, 'label': SOLAR_TERM_LABEL[name],
                            'scope': 'term:%s:%s' % (name, at.year)})
    for y, entries in LUNAR_DATES.items():
        for name, (m, d) in entries.items():
            at = _safe_date(y, m, d)
            if not at:
                continue
            if name == 'chunjie':
                chuxi = at - timedelta(days=1)
                if day == chuxi:
                    out.append({'kind': 'event', 'id': 'chuxi', 'label': EVENT_LABEL['chuxi'],
                                'scope': 'event:chuxi:%s' % y})
            for nm, before, after in LUNAR_WINDOWS:
                if nm != name:
                    continue
                # 春节本身给更长窗口，其它各一天左右。
                if -before <= (day - at).days <= after:
                    out.append({'kind': 'event', 'id': name, 'label': EVENT_LABEL[name],
                                'scope': 'event:%s:%s' % (name, y)})
            # chuxi inserted separately
            if name == 'chunjie' and -1 <= (day - at).days <= -1:
                pass
    # Solar-term duplicates near a date share scope; de-duplicate by kind/id.
    seen = set()
    clean = []
    for x in out:
        k = (x['scope'], x['id'])
        if k not in seen:
            seen.add(k)
            clean.append(x)
    season = {'kind': 'season', 'id': season_of(day), 'label': SEASON_LABEL[season_of(day)],
              'scope': season_scope(day)}
    return clean + [season]


def context_summary(day=None):
    if day is None:
        day = datetime.now(CN_TZ).date()
    return {'date': str(day), 'season': season_of(day),
            'buckets': [{'kind': x['kind'], 'id': x['id'], 'label': x['label'], 'scope': x['scope']}
                        for x in active_buckets(day)]}


def pool_for(bucket):
    kind, bid = bucket.get('kind'), bucket.get('id')
    solos = []
    if kind == 'event':
        solos = list(EVENT_SOLO.get(bid) or ())
    elif kind == 'term':
        solos = list(SOLAR_TERM_LINES.get(bid) or ())
    elif kind == 'season':
        solos = list(SEASON_LINES.get(bid) or ())
    scenes = []
    if kind == 'event':
        scenes = [list(sc) for sc in (EVENT_SCENES.get(bid) or ()) if len(sc) >= 2]
    return solos, scenes
