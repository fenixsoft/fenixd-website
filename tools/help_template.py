#!/usr/bin/env python3
"""help_template.py — 帮助文档页模板（页头 + 左侧分组导航 + 页内目录 + mermaid）。

被 build_site.py 的 md_to_html 调用。与旧模板（一行「返回文档中心」+ 正文）相比：
  - 复用站点页头（logo + 六项导航 + 语言切换），与五个一级页同构；
  - 左侧导航按上游目录分组（getting-started / guides / reference / runbooks / 附录），
    当前页高亮，分组标题可折叠；
  - 正文右侧/顶部提供页内目录（h2/h3 锚点），长文可快速跳转；
  - mermaid 渲染对齐 fenixd dashboard：startOnLoad:false + strict + 字号/字体双层配置，
    图加最大宽度约束不撑破版心，失败回退显示源码（不白屏）。
设计 token 与一级页共用（BMAD 纸墨蓝：Archivo / IBM Plex Mono / #0F35E0 / 2px 锐角）。
"""
from __future__ import annotations
import html as _html
import re

# 与 dashboard HELP_DOC_GROUPS 同构的分组顺序与中英标签
GROUPS = [
    ("getting-started", {"zh": "快速开始", "en": "Getting started"}),
    ("guides",          {"zh": "使用指南", "en": "Guides"}),
    ("reference",       {"zh": "参考手册", "en": "Reference"}),
    ("runbooks",        {"zh": "运维手册", "en": "Runbooks"}),
    ("",                {"zh": "附录", "en": "Appendix"}),
]

CSS = r"""
:root{--font-sans:"Archivo","Segoe UI","Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Hiragino Sans GB","Noto Sans SC",sans-serif;
--font-mono:"IBM Plex Mono",ui-monospace,"SFMono-Regular",Menlo,Consolas,"Microsoft YaHei UI","Microsoft YaHei",monospace;
--ink:#000;--ink-2:#1c2127;--paper:#f6f7f9;--paper-2:#edeff3;--line:#d3d8de;--line-2:#b6bdc7;
--muted:#5f6b7c;--muted-2:#7c8797;--blue:#0f35e0;--dark:#111418;--dark-muted:#a2acb9;--dark-line:#2e353e;
--header-h:64px;--side-w:268px;--rail-w:200px;--maxw:1280px}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%;scroll-padding-top:calc(var(--header-h) + 1rem)}
body{font-family:var(--font-sans);font-size:16px;line-height:1.65;color:var(--ink);background:#fff;-webkit-font-smoothing:antialiased}
img,svg{display:block;max-width:100%}
a{color:inherit;text-decoration:none}
button{font:inherit;cursor:pointer;background:none;border:0;color:inherit}
::selection{background:rgba(15,53,224,.16)}

/* ---------- 页头（与一级页同构，由模板注入真实 header 片段） ---------- */
header.site{position:sticky;top:0;z-index:100;background:rgba(255,255,255,.72);-webkit-backdrop-filter:blur(12px) saturate(1.4);backdrop-filter:blur(12px) saturate(1.4);border-bottom:1px solid var(--line)}
header.site .bar{display:flex;align-items:center;gap:2rem;height:var(--header-h);width:min(var(--maxw),100% - clamp(2.5rem,7vw,11rem));margin-inline:auto}
.brand{display:flex;align-items:center;gap:.6rem;font-weight:700;letter-spacing:-.02em;font-size:1.15rem}
.brand .logo-mark{width:32.5px;height:32.5px;flex:none}
.brand .logo-mark img{width:100%;height:100%;object-fit:contain;display:block}
.brand .logo-lockup{display:block;flex:none}
nav.main{display:flex;gap:1.6rem;margin-inline:auto}
nav.main a{font-size:.9rem;font-weight:500;color:var(--muted);padding:.35rem 0;position:relative}
nav.main a:hover,nav.main a[aria-current]{color:var(--blue)}
nav.main a[aria-current]::after{content:"";position:absolute;left:0;right:0;bottom:-2px;height:2px;background:var(--blue)}
.hact{display:flex;align-items:center;gap:1.1rem}
.gh{display:inline-flex;color:var(--muted)}
.burger{display:none}

/* ---------- 布局：左侧导航 + 正文 ---------- */
.shell{display:grid;grid-template-columns:var(--side-w) minmax(0,1fr) var(--rail-w);gap:clamp(1.5rem,3vw,3rem);
  width:min(var(--maxw),100% - clamp(2.5rem,7vw,11rem));margin-inline:auto;padding:clamp(1.5rem,3vw,2.5rem) 0 clamp(3rem,6vw,5rem);align-items:start}
/* ---------- 左侧导航 ---------- */
nav.side{position:sticky;top:calc(var(--header-h) + 1.25rem);align-self:start;max-height:calc(100vh - var(--header-h) - 2.5rem);overflow:auto;
  font-size:.875rem;padding-right:.5rem}
nav.side .grp{margin-bottom:1.1rem}
nav.side .grp>button{display:flex;align-items:center;justify-content:space-between;width:100%;font-family:var(--font-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--blue);padding:.35rem 0}
nav.side .grp>button svg{width:12px;height:12px;transition:transform .18s}
nav.side .grp.closed>button svg{transform:rotate(-90deg)}
nav.side ul{list-style:none;margin-top:.35rem;border-left:1px solid var(--line)}
nav.side li a{display:block;padding:.38rem .75rem;color:var(--muted);border-left:2px solid transparent;margin-left:-1px;line-height:1.4}
nav.side li a:hover{color:var(--ink)}
nav.side li a[aria-current]{color:var(--ink);font-weight:600;border-left-color:var(--blue);background:var(--paper)}
nav.side .cnt{color:var(--muted-2);letter-spacing:.04em}
nav.side .top{display:block;font-family:var(--font-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding:.4rem 0 .8rem;border-bottom:1px solid var(--line);margin-bottom:1rem}
nav.side .top:hover{color:var(--blue)}

/* ---------- 正文 ---------- */
article{min-width:0}
article h1{font-size:clamp(1.9rem,3.4vw,2.5rem);font-weight:600;letter-spacing:-.025em;line-height:1.15;margin:.2rem 0 .9rem}
article h2{font-size:1.45rem;font-weight:600;letter-spacing:-.015em;line-height:1.3;margin:2.4rem 0 .8rem;padding-top:1.6rem;border-top:1px solid var(--line)}
article h2:first-of-type{border-top:0;padding-top:0}
article h3{font-size:1.15rem;font-weight:600;line-height:1.35;margin:1.8rem 0 .55rem}
article h4{font-size:1rem;font-weight:600;margin:1.3rem 0 .4rem}
article p{color:var(--ink-2);margin:.75rem 0}
article strong{color:var(--ink);font-weight:600}
article ul,article ol{margin:.7rem 0 .7rem 1.5rem}
article li{margin:.3rem 0;color:var(--ink-2)}
article a{color:var(--blue);border-bottom:1px solid var(--line-2)}
article a:hover{border-color:var(--blue)}
article code{font-family:var(--font-mono);font-size:.86em;background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:.06em .35em}
article pre{background:#0f172a;color:#e2e8f0;border-radius:var(--radius,2px);padding:14px 16px;overflow-x:auto;font-size:13px;line-height:1.65;margin:1rem 0}
article pre code{background:none;border:0;padding:0;color:inherit;font-size:inherit}
article blockquote{margin:1rem 0;padding:.5rem 1rem;border-left:2px solid var(--line-2);color:var(--muted);background:var(--paper)}
article blockquote p{color:var(--muted)}
article hr{border:0;border-top:1px solid var(--line);margin:2rem 0}
article table{border-collapse:collapse;margin:1rem 0;font-size:.875rem;width:100%;display:block;overflow-x:auto}
article th,article td{border:1px solid var(--line);padding:.5em .75em;text-align:left;vertical-align:top;min-width:7em}
article th{background:var(--paper);font-weight:600;color:var(--ink)}
article img{margin:1rem 0;border:1px solid var(--line)}
article .meta{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--line);font-family:var(--font-mono);font-size:12px;color:var(--muted-2)}
.updated{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-family:var(--font-mono);font-size:12px;color:var(--muted-2);margin-bottom:1.2rem}

/* ---------- 页内目录（h2/h3） ---------- */
.toc{position:sticky;top:calc(var(--header-h) + 1.25rem);max-height:calc(100vh - var(--header-h) - 2.5rem);overflow:auto;
  border-left:2px solid var(--line);padding:.2rem 0 .2rem 1rem;margin:0;font-size:.8125rem;line-height:1.5}
.toc b{display:block;font-family:var(--font-mono);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted-2);margin-bottom:.55rem;font-weight:500}
.toc ul{list-style:none;margin:0}
.toc li{margin:.22rem 0}
.toc li a{color:var(--muted);border:0}
.toc li a:hover{color:var(--blue)}
.toc li.l3{padding-left:.85rem}
.toc li.l3 a{color:var(--muted-2)}

/* ---------- mermaid：对齐 dashboard，图不撑破版心 ---------- */
pre.mermaid{background:none;border:0;padding:0;margin:1.25rem 0;overflow-x:auto;text-align:center;max-width:100%}
pre.mermaid svg{max-width:100%;height:auto;margin:0 auto}
pre.mermaid.mm-err{background:var(--paper);border:1px solid var(--line);padding:12px;text-align:left;overflow:auto;font-family:var(--font-mono);font-size:12.5px;color:var(--muted);white-space:pre-wrap}

/* ---------- 响应式 ---------- */
@media (max-width:1180px){
  .shell{grid-template-columns:var(--side-w) minmax(0,1fr)}
  .toc{display:none}
}
@media (max-width:900px){
  nav.main{display:none}
  .burger{display:block;margin-left:auto}
  .shell{grid-template-columns:minmax(0,1fr);gap:1rem}
  nav.side{position:static;max-height:none;border:1px solid var(--line);background:var(--paper);padding:.75rem .9rem;margin-bottom:.5rem}
  nav.side ul{display:none}
  nav.side.open ul{display:block}
  nav.side .top{display:none}
  article{max-width:none}
}
@media (max-width:640px){
  article h1{font-size:1.7rem}
  article table{font-size:.82rem}
}
"""

JS = r"""
(function(){
  // 左侧导航分组折叠（窄屏默认收起）
  document.querySelectorAll('nav.side .grp>button').forEach(function(b){
    b.addEventListener('click',function(){ b.parentElement.classList.toggle('closed'); });
  });
  if(window.matchMedia('(max-width:900px)').matches){
    document.querySelectorAll('nav.side .grp').forEach(function(g){ if(!g.querySelector('[aria-current]')) g.classList.add('closed'); });
  }
  // 窄屏导航抽屉
  var burger=document.getElementById('nav-burger'), side=document.getElementById('side-nav');
  if(burger&&side) burger.addEventListener('click',function(){ side.classList.toggle('open'); });
  // 滚动时高亮当前小节（页内目录）
  var links=[...document.querySelectorAll('.toc a[href^="#"]')];
  if(links.length && 'IntersectionObserver' in window){
    var map={}; links.forEach(function(a){ map[a.getAttribute('href').slice(1)]=a; });
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){ if(e.isIntersecting){ links.forEach(function(l){l.style.color=''}); var a=map[e.target.id]; if(a) a.style.color='var(--blue)'; } });
    },{rootMargin:'-10% 0px -80% 0px'});
    Object.keys(map).forEach(function(id){ var el=document.getElementById(id); if(el) io.observe(el); });
  }
})();
(function(){
  // mermaid：配置与 fenixd dashboard 帮助页同构（字号/字体双层设置，规避 sequence 级联覆写）
  var blocks=document.querySelectorAll('pre.mermaid');
  if(!blocks.length) return;
  // 渲染前锁定源码：mermaid 11 会把 <style> 注入 pre，事后再读 textContent 得到的是 CSS
  var sources=[...blocks].map(function(p){ return p.textContent; });

  function failAll(){
    blocks.forEach(function(pre,i){ pre.classList.add('mm-err'); pre.textContent=sources[i]; });
  }
  function renderAll(){
    mermaid.initialize({startOnLoad:false,theme:'neutral',securityLevel:'strict',
      fontFamily:getComputedStyle(document.body).fontFamily,fontSize:14,
      themeVariables:{fontSize:'14px'},
      sequence:{actorFontSize:14,messageFontSize:14,noteFontSize:14}});
    var pending=[];
    blocks.forEach(function(pre,i){
      pending.push(mermaid.render('mm-'+i, sources[i]).then(function(r){
        pre.innerHTML=r.svg; pre.setAttribute('data-processed','true');
      }).catch(function(){ pre.classList.add('mm-err'); pre.textContent=sources[i]; }));
    });
    Promise.all(pending).then(function(){
      if(location.hash){ var el=document.querySelector(location.hash); if(el) el.scrollIntoView(); }
    });
  }
  // 异步加载，不阻塞首屏。来源按序尝试：
  //   1. jsdelivr（同版本，gzip 传输约 0.98MB，5s 内完成）
  //   2. 本站 /mermaid.min.js 兜底（自托管，但本站 CDN 对 .js 不压缩，约 3.5MB）
  // 实测本站 CDN 传输 3.5MB 原文时经常在 120s 内截断（357KB/685KB/1.8MB 不等），
  // 故把压缩源放前面，自托管仅作不可达时的后备。
  if(window.mermaid){ renderAll(); return; }
  var SOURCES=[
    'https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js',
    '../mermaid.min.js'
  ];
  var idx=0;
  (function load(){
    if(idx>=SOURCES.length){ failAll(); return; }
    var sc=document.createElement('script');
    sc.src=SOURCES[idx]; sc.async=true;
    sc.onload=function(){ if(window.mermaid) renderAll(); else { idx++; load(); } };
    sc.onerror=function(){ idx++; load(); };
    document.head.appendChild(sc);
  })();
})();
"""


def _esc(s: str) -> str:
    return _html.escape(s, quote=True)


def _slug(text: str) -> str:
    """与 md_to_html 的标题 id 生成规则保持一致。"""
    plain = re.sub(r"<[^>]+>", "", text)
    plain = re.sub(r"[^\w\u4e00-\u9fff\s-]", "", plain).strip().lower()
    return re.sub(r"[\s_]+", "-", plain)


def build_nav(docs: list[dict], current: str, lang: str) -> str:
    """生成左侧分组导航。docs: [{href,title,group}]；current: 当前页 href。"""
    by_group: dict[str, list[dict]] = {g: [] for g, _ in GROUPS}
    for d in docs:
        by_group.setdefault(d.get("group", ""), []).append(d)
    out = ['<nav class="side" id="side-nav" aria-label="' + ("文档导航" if lang == "zh" else "Documentation") + '">']
    out.append('<a class="top" href="../docs.html">' + ("← 文档中心" if lang == "zh" else "← Docs") + "</a>")
    for key, labels in GROUPS:
        items = by_group.get(key, [])
        if not items:
            continue
        has_cur = any(d["href"] == current for d in items)
        out.append('<div class="grp">')
        out.append('<button type="button" aria-expanded="%s">%s<span class="cnt">%d</span>'
                   % ("true" if has_cur else "true", _esc(labels[lang]), len(items)))
        out.append('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"/></svg>')
        out.append("</button><ul>")
        for d in items:
            cur = ' aria-current="page"' if d["href"] == current else ""
            out.append('<li><a href="%s"%s>%s</a></li>' % (_esc(d["href"]), cur, _esc(d["title"])))
        out.append("</ul></div>")
    out.append("</nav>")
    return "".join(out)


def build_toc(body_html: str, lang: str) -> str:
    """从正文 h2/h3 生成页内目录（无标题则返回空串）。"""
    heads = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h\1>', body_html, re.S)
    if len(heads) < 2:
        return ""
    items = []
    for lv, hid, inner in heads:
        txt = _esc(re.sub(r"<[^>]+>", "", inner))
        items.append('<li class="l%s"><a href="#%s">%s</a></li>' % (lv, hid, txt))
    label = "本页目录" if lang == "zh" else "On this page"
    return '<div class="toc"><b>%s</b><ul>%s</ul></div>' % (label, "".join(items))


def render_page(*, body_html: str, title: str, fname: str, lang: str,
                header_html: str, docs: list[dict], current_href: str,
                updated: str = "", version: str = "") -> str:
    """拼装完整帮助页。header_html 为从一级页提取的 <header> 片段（已含站点导航）。"""
    toc = build_toc(body_html, lang)
    nav = build_nav(docs, current_href, lang)
    meta_bits = []
    if updated:
        meta_bits.append(("最后更新：" if lang == "zh" else "Updated: ") + _esc(updated))
    if version:
        meta_bits.append(("适用版本：" if lang == "zh" else "Applies to: ") + _esc(version))
    updated_html = '<div class="updated">%s</div>' % "".join("<span>%s</span>" % b for b in meta_bits) if meta_bits else ""
    foot = ("本页由 Fenixd 仓库 docs/help/%s 渲染生成。" if lang == "zh" else "Rendered from docs/help/%s in the Fenixd repository.") % _esc(fname)
    has_mm = 'class="mermaid"' in body_html
    lang_attr = "zh-CN" if lang == "zh" else "en"
    help_word = "帮助" if lang == "zh" else "Help"
    # mermaid.min.js 由页面 JS 异步加载（带重试），不再放阻塞式 <script src>
    mm_script = ""
    page_js = "<script>" + JS + "</script>" if (has_mm or toc) else ""
    # 用拼接而非 % 格式化：CSS/JS 里含大量 % 与花括号，会被 pyformat 误读
    return (
        '<!DOCTYPE html><html lang="' + lang_attr + '"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + _esc(title) + ' · Fenixd ' + help_word + '</title><style>' + CSS + '</style></head><body>'
        + header_html
        + '<div class="shell">' + nav + '<article><h1>' + _esc(title) + '</h1>' + updated_html + body_html
        + '<p class="meta">' + foot + '</p></article>' + (toc or '<div class="toc-rail-spacer"></div>') + '</div>'
        + mm_script + page_js
        + '</body></html>'
    )
