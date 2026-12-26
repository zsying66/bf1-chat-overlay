# -*- coding: utf-8 -*-
"""LLM 生成插件：调用 OpenAI 兼容接口，实时生成小剧场/对话

配置（config.json 的 llm 段）：
{
  "enabled": true,
  "base_url": "https://api.deepseek.com/v1",
  "api_key": "sk-...",            // 或环境变量 DEEPSEEK_API_KEY / OPENAI_API_KEY
  "model": "deepseek-chat",
  "temperature": 0.9,
  "max_tokens": 160,
  "timeout_sec": 12,
  "min_interval_sec": 60
}

启用后：smart_chat 的预设小剧场会停用（设置 cfg['_llm_active']），由本插件定时生成。
生成失败/超时会自动回退（不设置 _llm_active，smart_chat 的模板场景继续可用）。
"""
import json, os, re, threading, time, urllib.request, traceback
import queue

PLUGIN = {'name': 'llm_chat'}
_q = queue.Queue()
_state = {'last_req': 0.0, 'pending': [], 'busy': False, 'kills': {}, 'names': []}

def _cfg(ctx):
    return ctx.cfg.get('llm', {}) or {}

def _key(ctx):
    c = _cfg(ctx)
    return c.get('api_key') or os.environ.get('DEEPSEEK_API_KEY') or os.environ.get('OPENAI_API_KEY') or ''

def on_start(ctx):
    c = _cfg(ctx)
    if c.get('enabled') and _key(ctx):
        ctx.cfg['_llm_active'] = True
        try:
            with open(os.path.join(ctx.app_p_root if hasattr(ctx,'app_p_root') else '.', 'overlay.log'), 'a', encoding='utf-8') as f:
                f.write('[llm] enabled, base=%s model=%s\n' % (c.get('base_url'), c.get('model')))
        except Exception:
            pass
    else:
        ctx.cfg['_llm_active'] = False

def _build_prompt(ctx):
    names = list(ctx.app.name_map.items())
    if not names:
        return None
    import random
    sample = random.sample(names, min(5, len(names)))
    lines = []
    for idx, nm in sample:
        lines.append('- %s（人設 %s，語言 %s）' % (nm, ctx.personality(idx), ctx.lang(idx)))
    kills = _state['kills']
    top = sorted(kills.items(), key=lambda kv: -kv[1])[:3]
    kill_txt = '；'.join('%s %d 殺' % (ctx.name_of(i), n) for i, n in top) or '暫無'
    prompt = (
        '你是《戰地1》離線對局的玩家聊天生成器。參與者（名字/人設/語言）：\n' + '\n'.join(lines) +
        '\n最近的擊殺：' + kill_txt +
        '\n請生成 2-4 行小隊聊天，要求：像真人在打遊戲時隨口說的；短句；可以有火藥味、玩梗（比如空爆梗 "KONG BAO BU JIN?"）、口語化；不要任何解釋；每行格式必須是：名字: 內容。名字必須從參與者裡選。'
    )
    return prompt

def _request(ctx, prompt):
    c = _cfg(ctx)
    base = (c.get('base_url') or 'https://api.deepseek.com/v1').rstrip('/')
    body = json.dumps({
        'model': c.get('model') or 'deepseek-chat',
        'messages': [{'role': 'system', 'content': '你只輸出聊天行，格式：名字: 內容，不要解釋。'},
                     {'role': 'user', 'content': prompt}],
        'temperature': float(c.get('temperature', 0.9)),
        'max_tokens': int(c.get('max_tokens', 160)),
        'stream': False,
    }).encode('utf-8')
    req = urllib.request.Request(base + '/chat/completions', data=body, method='POST', headers={
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + _key(ctx),
    })
    with urllib.request.urlopen(req, timeout=float(c.get('timeout_sec', 12))) as r:
        data = json.loads(r.read().decode('utf-8', 'ignore'))
    return data['choices'][0]['message']['content']

def _worker(ctx, prompt):
    try:
        text = _request(ctx, prompt)
        _q.put(('ok', text))
    except Exception as e:
        _q.put(('err', repr(e)))

def _parse(ctx, text):
    out = []
    for line in text.splitlines():
        m = re.match(r'^\s*([^:：]{1,24})[:：]\s*(.+?)\s*$', line)
        if not m:
            continue
        name, content = m.group(1).strip(), m.group(2).strip()
        idx = None
        for i, nm in ctx.app.name_map.items():
            if nm == name:
                idx = i; break
        if idx is None:
            continue
        out.append((idx, content))
    return out

def on_tick(ctx):
    now = time.time()
    # 收结果
    while True:
        try:
            kind, payload = _q.get_nowait()
        except queue.Empty:
            break
        _state['busy'] = False
        if kind == 'ok':
            lines = _parse(ctx, payload)
            if lines:
                t = 0.0
                for idx, content in lines[:4]:
                    _state['pending'].append({'due': now + t, 'idx': idx, 'text': content})
                    t += 1.0 + ctx.rnd.random() * 0.8
                ctx.cfg['_llm_active'] = True
        else:
            try:
                with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'overlay.log'), 'a', encoding='utf-8') as f:
                    f.write('[llm] request failed: %s\n' % payload)
            except Exception:
                pass
    # 发已排期的行
    for item in list(_state['pending']):
        if now >= item['due']:
            ctx.say(ctx.name_of(item['idx']), ctx.transform(item['idx'], item['text']), 'team')
            _state['pending'].remove(item)
    # 统计击杀
    for line in ctx.log_lines():
        m = re.search(r'native_kill shooter=(\d+) victim=(\d+)', line)
        if m:
            i = int(m.group(1)); _state['kills'][i] = _state['kills'].get(i, 0) + 1
    # 定时生成
    c = _cfg(ctx)
    if not c.get('enabled') or not _key(ctx):
        return
    if _state['busy']:
        return
    interval = float(c.get('min_interval_sec', 60))
    if now - _state['last_req'] < interval:
        return
    prompt = _build_prompt(ctx)
    if not prompt:
        return
    _state['last_req'] = now
    _state['busy'] = True
    threading.Thread(target=_worker, args=(ctx, prompt), daemon=True).start()