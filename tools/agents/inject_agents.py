#!/usr/bin/env python3
"""inject_agents.py — 把 Agent 清单（来自上游 agents/*.md）注入首页 HTML。

三步：
  1. 替换 03 段网格为按上游目录生成的 17 张卡片（data-agent-slug）
  2. 注入 <script type="application/json" id="agent-prompts">：slug -> 提示词全文 + 中英名称/描述
  3. 注入提示词弹窗 DOM + CSS + JS（点击/回车打开，ESC 关闭，Markdown 轻量渲染）
同一份逻辑既用于原型预览，也用于 build_site.py 构建期（保证线上与预览同构）。
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from agents_data import load_agents, render_cards, PHASE_LABEL  # noqa: E402

_I18N_MARKER = "window.PROTO_I18N = "


def _i18n_span(html: str):
    """定位 PROTO_I18N 字典的精确跨度：锚定字面量标记，再做括号配对（跳过字符串字面量）。"""
    i = html.find(_I18N_MARKER)
    if i < 0:
        raise SystemExit("inject_agents: PROTO_I18N marker not found")
    s = html.find("{", i + len(_I18N_MARKER))
    depth = 0
    in_str = esc = False
    for k in range(s, len(html)):
        ch = html[k]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return s, k + 1
    raise SystemExit("inject_agents: PROTO_I18N dict not closed")

AGENTS_GRID_RE = re.compile(
    r'<div class="grid-cells rv grid-4" data-proto-id="home-agents-grid">.*?\n      </div>(?=\n      <p class="agents-note)',
    re.S)

PROMPT_CSS = '''
/* ---- agent prompt modal ---- */
.cell.agent{cursor:pointer;transition:border-color .18s var(--ease),transform .18s var(--ease),box-shadow .18s var(--ease)}
.cell.agent:hover,.cell.agent:focus-visible{border-color:var(--color-line-2);transform:translateY(-2px);box-shadow:0 6px 18px rgba(28,33,39,.08);outline:none}
.cell.agent:focus-visible{box-shadow:0 0 0 2px var(--color-blue)}
.cell.agent .agent-more{display:inline-flex;margin-top:auto;padding-top:.85rem;font-family:var(--font-mono);font-size:12px;line-height:1.5;letter-spacing:.04em;color:var(--color-blue);border-bottom:1px solid transparent}
.cell.agent:hover .agent-more{border-color:var(--color-blue)}
.apm{position:fixed;inset:0;z-index:320;display:none;align-items:center;justify-content:center;padding:clamp(.75rem,3vw,2.5rem);background:rgba(17,20,24,.72)}
.apm.on{display:flex}
.apm-box{display:flex;flex-direction:column;width:80vw;height:90vh;max-height:90vh;background:#fff;border:1px solid var(--color-line-2);border-radius:var(--radius);overflow:hidden;box-shadow:0 24px 64px rgba(0,0,0,.28)}
.apm-head{display:flex;align-items:flex-start;gap:1rem;padding:1.1rem 1.3rem;border-bottom:1px solid var(--color-line);background:var(--color-paper)}
.apm-head .face{width:2.6rem;height:2.6rem;border:1.25px solid var(--color-ink);border-radius:var(--radius);display:flex;align-items:center;justify-content:center;color:var(--color-ink);flex:none;background:#fff}
.apm-head .face svg{width:19px;height:19px}
.apm-head .meta{display:flex;gap:.6rem;align-items:center;font-family:var(--font-mono);font-size:12px;line-height:1.5;color:var(--color-blue)}
.apm-head h3{font-size:1.15rem;font-weight:600;letter-spacing:-.01em;margin:.2rem 0 .05rem}
.apm-head .role{font-family:var(--font-mono);font-size:.78rem;color:var(--color-muted-ink)}
.apm-head .spacer{flex:1}
.apm-close{border:1px solid var(--color-line);border-radius:var(--radius);padding:.4rem .7rem;font-family:var(--font-mono);font-size:12px;line-height:1.5;color:var(--color-muted-ink);background:#fff}
.apm-close:hover{border-color:var(--color-ink);color:var(--color-ink)}
.apm-src{font-family:var(--font-mono);font-size:12px;line-height:1.5;color:var(--color-muted-ink);border:1px solid var(--color-line);border-radius:var(--radius);padding:.4rem .7rem;background:#fff;text-decoration:none}
.apm-src:hover{border-color:var(--color-blue);color:var(--color-blue)}
.apm-body .apm-loading{color:var(--color-muted-ink);font-family:var(--font-mono);font-size:13px}
.apm-body .apm-error{color:#b42318;font-family:var(--font-mono);font-size:13px}
.apm-body{overflow:auto;padding:1.2rem 1.4rem 1.6rem;font-size:14px;line-height:1.7;color:var(--color-ink-2)}
.apm-body pre{white-space:pre-wrap;word-break:break-word;font-family:var(--font-mono);font-size:12.5px;line-height:1.7;background:none;border:0;padding:0;margin:0;color:inherit}
.apm-body h1,.apm-body h2,.apm-body h3,.apm-body h4{font-family:var(--font-sans);letter-spacing:0;color:var(--color-ink);margin:1.3em 0 .5em;line-height:1.35}
.apm-body h1{font-size:1.15rem}.apm-body h2{font-size:1.02rem}.apm-body h3,.apm-body h4{font-size:.95rem}
.apm-body p{margin:.55em 0}
.apm-body ul,.apm-body ol{margin:.55em 0 .55em 1.4em}
.apm-body li{margin:.25em 0}
.apm-body code{font-family:var(--font-mono);font-size:.88em;background:var(--color-paper);border:1px solid var(--color-line);border-radius:3px;padding:.05em .35em}
.apm-body pre code{background:none;border:0;padding:0;font-size:inherit}
.apm-body strong{font-weight:600;color:var(--color-ink)}
.apm-body blockquote{margin:.7em 0;padding:.35em 1em;border-left:2px solid var(--color-line-2);color:var(--color-muted-ink)}
.apm-body hr{border:0;border-top:1px solid var(--color-line);margin:1.2em 0}
.apm-body table{border-collapse:collapse;margin:.8em 0;font-size:.86rem}
.apm-body th,.apm-body td{border:1px solid var(--color-line);padding:.35em .6em;text-align:left;vertical-align:top}
.apm-body th{background:var(--color-paper);font-weight:600}
.apm-foot{display:flex;justify-content:space-between;gap:1rem;padding:.6rem 1.3rem;border-top:1px solid var(--color-line);font-family:var(--font-mono);font-size:12px;line-height:1.5;color:var(--color-muted-ink-2)}
@media (max-width:640px){.apm-head{flex-wrap:wrap}.apm-head .spacer{display:none}}
'''

PROMPT_JS = r'''
/* ============ agent prompt modal ============ */
(function(){
  var dataEl=document.getElementById('agent-prompts');
  if(!dataEl) return;
  var AG; try{AG=JSON.parse(dataEl.textContent)}catch(e){return}
  var PH_ZH=%s, PH_EN=%s;
  var SRC=%s;
  var PROMPTS_URL=%s;
  var modal=document.getElementById('apm');
  if(!modal) return;
  var box=modal.querySelector('.apm-box'), face=modal.querySelector('.apm-head .face'),
      meta=modal.querySelector('.apm-head .meta'), title=modal.querySelector('.apm-head h3'),
      role=modal.querySelector('.apm-head .role'), body=modal.querySelector('.apm-body'),
      src=modal.querySelector('.apm-src'), foot=modal.querySelector('.apm-foot .apm-lines');
  var ICONS=%s;
  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
  // 轻量 Markdown → HTML：先整体转义，再按行识别结构（代码围栏 / 标题 / 列表 / 引用 / 表格 / 分隔线）
  function md(src){
    var lines=src.replace(/\r\n?/g,'\n').split('\n'), out=[],i=0,inCode=false,code=[],list=null;
    function closeList(){ if(list){out.push('</'+list+'>');list=null} }
    while(i<lines.length){
      var l=lines[i];
      if(/^```/.test(l)){ if(inCode){out.push('<pre><code>'+esc(code.join('\n'))+'</code></pre>');code=[];inCode=false} else {closeList();inCode=true} i++;continue }
      if(inCode){code.push(l);i++;continue}
      var h=/^(#{1,4})\s+(.*)$/.exec(l);
      if(h){closeList();var lv=h[1].length;out.push('<h'+lv+'>'+inline(h[2])+'</h'+lv+'>');i++;continue}
      if(/^\s*(---|\*\*\*)\s*$/.test(l)){closeList();out.push('<hr>');i++;continue}
      if(/^\s*\|.*\|\s*$/.test(l)){
        closeList();var rows=[];
        while(i<lines.length&&/^\s*\|.*\|\s*$/.test(lines[i])){rows.push(lines[i].trim().replace(/^\||\|$/g,'').split('|').map(function(c){return c.trim()}));i++}
        rows=rows.filter(function(r){return !r.every(function(c){return /^:?-+:?$/.test(c)})});
        if(rows.length){var t='<table><thead><tr>'+rows[0].map(function(c){return '<th>'+inline(c)+'</th>'}).join('')+'</tr></thead><tbody>';
          for(var r=1;r<rows.length;r++){t+='<tr>'+rows[r].map(function(c){return '<td>'+inline(c)+'</td>'}).join('')+'</tr>'}
          out.push(t+'</tbody></table>')}
        continue}
      var q=/^>\s?(.*)$/.exec(l);
      if(q){closeList();var qs=[];while(i<lines.length&&/^>\s?/.test(lines[i])){qs.push(lines[i].replace(/^>\s?/,''));i++}out.push('<blockquote>'+inline(qs.join(' '))+'</blockquote>');continue}
      var ul=/^\s*[-*]\s+(.*)$/.exec(l), ol=/^\s*\d+\.\s+(.*)$/.exec(l);
      if(ul||ol){var want=ul?'ul':'ol';if(list!==want){closeList();list=want;out.push('<'+want+'>')}
        // 续行以原始 Markdown 累加，整体过 inline()，避免 **…** / `…` 漏转换；子项前占位换行
        var item=[(ul||ol)[1]];i++;
        var base=/^\s*/.exec(l)[0].length;
        while(i<lines.length){
          var nx=lines[i];
          if(!nx.trim()){i++;continue}
          var ind=/^\s*/.exec(nx)[0].length;
          if(ind<=base) break;
          var sub=/^\s*([-*]|\d+\.)\s+(.*)$/.exec(nx);
          if(sub){item.push('\u0001'+sub[2])} else {item.push(nx.trim())}
          i++;
        }
        out.push('<li>'+inline(item.join(' ')).replace(/\u0001/g,'<br>')+'</li>');continue}
      if(!l.trim()){closeList();i++;continue}
      closeList();var ps=[];while(i<lines.length&&lines[i].trim()&&!/^(#{1,4}\s|```|\||\s*([-*]|\d+\.)\s|>|---)/.test(lines[i])){ps.push(lines[i].trim());i++}
      out.push('<p>'+inline(ps.join(' '))+'</p>');
    }
    if(inCode&&code.length)out.push('<pre><code>'+esc(code.join('\n'))+'</code></pre>');
    closeList();
    return out.join('');
    function inline(s){
      s=esc(s);
      s=s.replace(/`([^`]+)`/g,'<code>$1</code>');
      s=s.replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>');
      // 链接用占位符标记，渲染后以 DOM API 建立锚点元素（不在 JS 里拼接带 href 属性的 HTML 字符串，
      // 形态（会被 build_site.verify 的资源引用扫描误判为站内死链）
      s=s.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,function(_,t,u){return '\u0002'+t+'\u0003'+u+'\u0004'});
      return s;
    }
  }
  // 按需加载提示词：首次点击 fetch，之后内存缓存；失败在弹窗内提示，不静默。
  var promptCache={},pending={};
  function loadPrompt(slug){
    if(promptCache[slug]!==undefined) return Promise.resolve(promptCache[slug]);
    if(pending[slug]) return pending[slug];
    pending[slug]=fetch(PROMPTS_URL,{credentials:'same-origin'})
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
      .then(function(all){
        Object.keys(all).forEach(function(k){ promptCache[k]=all[k]; });  // 一次取回，后续零请求
        pending[slug]=null;
        if(promptCache[slug]===undefined) throw new Error('missing prompt: '+slug);
        return promptCache[slug];
      })
      .catch(function(err){ pending[slug]=null; throw err; });
    return pending[slug];
  }
  function open(slug){
    var a=AG[slug]; if(!a) return;
    var lang=(window.__lang==='en')?'en':'zh';
    face.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(ICONS[a.phase]||ICONS.ops)+'</svg>';
    meta.textContent=(lang==='en'?PH_EN:PH_ZH)[a.phase]+' · '+a.slug;
    title.textContent=lang==='en'?a.name_en:a.name_zh;
    // 标题下不再重复显示 slug（卡片与头部 meta 已有）；文件标题作为副题
    var roleEl=modal.querySelector('.apm-head .role');
    if(roleEl){roleEl.textContent=a.title}
    var langNow=(window.__lang==='en')?'en':'zh';
    body.innerHTML='<p class="apm-loading">'+(langNow==='en'?'Loading prompt…':'正在加载提示词…')+'</p>';
    loadPrompt(slug).then(function(text){
      // 已关闭、或已切到别的 agent / 别的语言：丢弃这次结果
      if(!modal.classList.contains('on')||title.textContent!==((window.__lang==='en')?a.name_en:a.name_zh)) return;
      body.innerHTML=md(text);
      // 把 texturl 占位替换为真实 <a>（DOM API，不经字符串拼接）
      (function(){
        var walker=document.createTreeWalker(body,NodeFilter.SHOW_TEXT),nodes=[],n;
        while((n=walker.nextNode())) if(n.nodeValue.indexOf('\u0002')>-1) nodes.push(n);
        nodes.forEach(function(node){
          var frag=document.createDocumentFragment(),parts=node.nodeValue.split(/(\u0002[^\u0003]*\u0003[^\u0004]*\u0004)/);
          parts.forEach(function(p){
            var m=/^\u0002([^\u0003]*)\u0003([^\u0004]*)\u0004$/.exec(p);
            if(m){var a2=document.createElement('a');a2.href=m[2];a2.target='_blank';a2.rel='noopener';a2.textContent=m[1];frag.appendChild(a2)}
            else if(p){frag.appendChild(document.createTextNode(p))}
          });
          node.parentNode.replaceChild(frag,node);
        });
      })();
    }).catch(function(err){
      body.innerHTML='<p class="apm-error">'+((langNow==='en')?'Failed to load prompt: ':'提示词加载失败：')+String((err&&err.message)||err)+'</p>';
    });
    src.href=SRC.replace('__SLUG__',slug);
    src.textContent=lang==='en'?'View source on GitHub':'在 GitHub 查看源文件';
    foot.textContent=(lang==='en'?'system prompt · ':'系统提示词 · ')+a.lines+(lang==='en'?' lines':' 行');
    modal.classList.add('on'); document.body.style.overflow='hidden';
    modal.querySelector('.apm-close').focus();
  }
  function close(){ modal.classList.remove('on'); document.body.style.overflow=''; }
  document.querySelectorAll('[data-agent-slug]').forEach(function(card){
    card.addEventListener('click',function(){open(card.getAttribute('data-agent-slug'))});
    card.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();open(card.getAttribute('data-agent-slug'))}});
  });
  modal.addEventListener('click',function(e){if(e.target===modal)close()});
  modal.querySelector('.apm-close').addEventListener('click',close);
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&modal.classList.contains('on'))close()});
})();
'''

MODAL_HTML = '''<!-- agent prompt modal -->
<div class="apm" id="apm" role="dialog" aria-modal="true" aria-labelledby="apm-title">
  <div class="apm-box">
    <div class="apm-head">
      <div class="face"></div>
      <div>
        <div class="meta"></div>
        <h3 id="apm-title"></h3>
      </div>
      <span class="spacer"></span>
      <a class="apm-src" href="#" target="_blank" rel="noopener">GitHub</a>
      <button class="apm-close" type="button" data-i18n="agents.close">关闭 ESC</button>
    </div>
    <div class="apm-body"></div>
    <div class="apm-foot"><span data-i18n="agents.source">来自 fenixd 仓库 agents/ 目录</span><span class="apm-lines"></span></div>
  </div>
</div>
'''

ICONS_JSON = json.dumps({
    "gate": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "implement": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "verify": '<path d="M10 2v7.31"/><path d="M14 9.3V1.99"/><ellipse cx="16" cy="18" rx="2" ry="1"/><path d="M8.9 8.9c-.6.6-1.5.9-2.4.7"/><circle cx="12" cy="12" r="10"/>',
    "selfheal": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    "ops": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "knowledge": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
}, ensure_ascii=False)


def inject(html: str, agents: list[dict], source_base: str,
           source_branch: str = "main", prompts_path=None) -> str:
    """把 Agent 卡片 / 数据 / 弹窗注入首页 HTML（幂等）。

    prompts_path: 提示词全文 JSON 的落盘路径（按需加载）；None 表示不落盘。
    """
    # 1) cards
    if not AGENTS_GRID_RE.search(html):
        raise SystemExit("agents grid anchor not found")
    html = AGENTS_GRID_RE.sub(
        lambda m: '<div class="grid-cells rv grid-4" data-proto-id="home-agents-grid">\n        '
                  + render_cards(agents) + '\n      </div>', html, count=1)

    # 2) data + modal DOM
    # 按需加载：卡片渲染只需轻量元数据（名称/阶段/描述，几 KB）；提示词全文
    # （数百 KB）移到独立 JSON，首次点击卡片时才 fetch 并缓存。
    meta_payload = {a["slug"]: {"slug": a["slug"], "phase": a["phase"],
                                "name_zh": a["name_zh"], "name_en": a["name_en"],
                                "desc_zh": a["desc_zh"], "desc_en": a["desc_en"],
                                "title": a["title"], "lines": a["lines"]} for a in agents}
    prompt_payload = {a["slug"]: a["prompt"] for a in agents}
    data_tag = ('<script type="application/json" id="agent-prompts">'
                + json.dumps(meta_payload, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    html = html.replace(MODAL_HTML, "")
    html = html.replace('<!-- lightbox -->', MODAL_HTML + '\n<!-- lightbox -->', 1)
    html = html.replace('data-proto-id="home-agents-grid">', 'data-proto-id="home-agents-grid" data-agent-count="%d">' % len(agents), 1)
    html = re.sub(r'<script type="application/json" id="agent-prompts">.*?</script>\n?', '', html, flags=re.S)
    html = html.replace('<script>\n/* ============ i18n ============ */',
                        data_tag + '\n<script>\n/* ============ i18n ============ */', 1)

    # 3) CSS + JS — 幂等：先剥除全部旧副本，再各插入恰好一次，并对落点做计数断言
    #    （不能锚在 annotator 标签上：sanitize 步骤会先把它删掉，导致静默丢失）
    html = html.replace(PROMPT_CSS, "")
    n_style = html.count('</style>')
    if n_style < 1:
        raise SystemExit("inject_agents: no </style> anchor for modal CSS")
    i_last = html.rfind('</style>')
    html = html[:i_last] + PROMPT_CSS + html[i_last:]

    js = PROMPT_JS % (json.dumps(PHASE_LABEL["zh"], ensure_ascii=False),
                      json.dumps(PHASE_LABEL["en"], ensure_ascii=False),
                      json.dumps(source_base + source_branch + "/agents/__SLUG__.md"),
                      json.dumps("assets/agent-prompts.json"),
                      ICONS_JSON)
    html, _ = re.subn(r'<script>\s*/\* ============ agent prompt modal ============ \*/.*?\}\)\(\);\s*</script>\n?', '', html, flags=re.S)
    if html.count(PROMPT_JS.split('%s')[0].strip()[:40]) and 'apm-close' in html.split('<script>')[-1]:
        pass  # already present (defensive; normal path is insertion below)
    n_body = html.count('</body>')
    if n_body != 1:
        raise SystemExit("inject_agents: expected exactly one </body>, found %d" % n_body)
    html = html.replace('</body>', '<script>' + js + '</script>\n</body>', 1)

    # 提示词全文落独立 JSON（页面同级 assets/），不内嵌进 HTML
    if prompts_path is not None:
        prompts_path.parent.mkdir(parents=True, exist_ok=True)
        prompts_path.write_text(
            json.dumps(prompt_payload, ensure_ascii=False).replace("</", "<\\/"), encoding="utf-8")

    # integrity gates
    if html.count('id="apm"') != 1 or html.count('id="agent-prompts"') != 1:
        raise SystemExit("inject_agents: modal/data tag count drift")
    if html.count('/* ---- agent prompt modal ---- */') != 1:
        raise SystemExit("inject_agents: modal CSS count != 1")
    if html.count('.apm{position:fixed') != 1 or html.count('.apm-box{') != 1:
        raise SystemExit("inject_agents: modal CSS duplicated (%d / %d)" % (html.count('.apm{position:fixed'), html.count('.apm-box{')))
    if html.count("/* ============ agent prompt modal ============ */") != 1:
        raise SystemExit("inject_agents: modal JS count != 1")
    return html


_NUM_ZH = {13: "十三", 14: "十四", 15: "十五", 16: "十六", 17: "十七", 18: "十八", 19: "十九", 20: "二十"}


def inject_i18n(html: str, n_agents: int | None = None) -> str:
    """补弹窗用到的 i18n 键（幂等）。角色数量由实际加载的清单决定，不硬编码。"""
    s, e = _i18n_span(html)
    d = json.loads(html[s:e])
    if n_agents is None:
        import re as _re
        m = _re.search(r'data-agent-count="(\d+)"', html)
        n_agents = int(m.group(1)) if m else html.count('data-agent-slug=')
    zh_num = _NUM_ZH.get(n_agents, str(n_agents))
    en_num = {16: "Sixteen", 17: "Seventeen"}.get(n_agents, str(n_agents))
    d["zh"].update({"agents.view": "查看提示词 →", "agents.close": "关闭 ESC",
                    "agents.source": "来自 fenixd 仓库 agents/ 目录",
                    "p3.stmt": zh_num + "类命名角色，各自锚定一个阶段。",
                    "p3.lede": "从方案评审到知识蒸馏，各就其位。Agent 之间通过文件交接工作，而不是聊天记录；角色清单随仓库演进持续扩展。点击卡片查看该角色的系统提示词。"})
    d["en"].update({"agents.view": "View prompt →", "agents.close": "Close ESC",
                    "agents.source": "From the fenixd repository agents/ directory",
                    "p3.stmt": en_num + " named roles, each anchored to a phase.",
                    "p3.lede": "From spec review to knowledge distillation, each in place. Agents hand work off through files, not chat history; the roster keeps growing with the repository. Click a card to read that role's system prompt."})
    # 每张卡片的 name / phase / desc 键（值来自注入到页面的 payload，保持单一数据源）
    import json as _json
    m = re.search(r'<script type="application/json" id="agent-prompts">(.*?)</script>', html, re.S)
    if m:
        payload = _json.loads(m.group(1).replace("<\\/", "</"))
        ph = {"gate": ("立项门禁", "Gate"), "implement": ("实现", "Implement"), "verify": ("验证", "Verify"),
              "selfheal": ("自愈", "Self-heal"), "ops": ("运维", "Ops"), "knowledge": ("知识", "Knowledge")}
        for slug, a in payload.items():
            k = "agent." + slug
            d["zh"][k + ".name"] = a["name_zh"]; d["en"][k + ".name"] = a["name_en"]
            d["zh"][k + ".desc"] = a["desc_zh"]; d["en"][k + ".desc"] = a["desc_en"]
            d["zh"][k + ".phase"], d["en"][k + ".phase"] = ph[a["phase"]]
    return _splice(html, s, e, d)


def _splice(html: str, s: int, e: int, d: dict) -> str:
    return html[:s] + json.dumps(d, ensure_ascii=False, indent=2) + html[e:]
