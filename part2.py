"""PART 2 — Sunburst Chart · Parallel Coordinates Plot · Scatter Plot."""
import json
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from common import (AGE, AGEC, LG, LGO, LCOL, POSN, PCOL, POSO, ALLF, Page,
                    field, per, gcol, mix, rgba, style, show, legend,
                    gradient_css, player_picker, html_frame, launch)
from themes import current_theme, canvas_theme_json
def gk_scatter(gk, min_mp=5, lg='All', color='Save %'):
    g = gk[(gk.MP >= min_mp) & gk.GA.notna() & gk.SavePct.notna()]
    if lg != 'All':
        g = g[g.League == lg]
    if g.empty:
        return style(go.Figure()), 0, 0.
    b, a = np.polyfit(g.MP, g.GA, 1) if len(g) > 1 and g.MP.nunique() > 1 else (0., float(g.GA.mean()))
    res = g.GA - (a + b * g.MP)
    lbl = set(res.abs().nlargest(10).index)
    hv = [f'<b>{p.Player}</b><br>{p.Squad} · {p.League}<br>{p.MP:.0f} matches · {p.GA:.0f} goals conceded ({p.GA / p.n90:.2f} /90)'
          f'<br>Save %{p.SavePct:.1f} · {p.Saves:.0f} saves<br>PSxG+/− {p.PSxG_plusminus:+.1f}' for p in g.itertuples()]
    hv = dict(zip(g.index, hv))
    size = lambda q: 7 + np.sqrt(q.Saves.fillna(0)) * 1.4
    fig = go.Figure()
    if color == 'League':
        for l in LG:
            q = g[g.League == l]
            if len(q):
                fig.add_trace(go.Scatter(x=q.MP, y=q.GA, mode='markers+text', name=l, text=[n if i in lbl else '' for i, n in zip(q.index, q.Player)],
                                         textposition='top center', textfont=dict(size=10), hovertext=[hv[i] for i in q.index], hoverinfo='text',
                                         marker=dict(size=size(q), color=LCOL[l], opacity=.85, line=dict(width=1.5, color='#fff'))))
    else:
        k = 'SavePct' if color == 'Save %' else 'PSxG_plusminus'
        cs = [[0, '#d93025'], [.5, '#ffd60a'], [1, '#0b8f5a']] if k == 'SavePct' else [[0, '#d93025'], [.5, '#f8fafc'], [1, '#2563eb']]
        fig.add_trace(go.Scatter(x=g.MP, y=g.GA, mode='markers+text', name='Goalkeepers', showlegend=False,
                                 text=[n if i in lbl else '' for i, n in zip(g.index, g.Player)], textposition='top center', textfont=dict(size=10),
                                 hovertext=[hv[i] for i in g.index], hoverinfo='text',
                                 marker=dict(size=size(g), color=g[k], colorscale=cs, cmid=0 if k == 'PSxG_plusminus' else None, showscale=True,
                                             colorbar=dict(title=color, thickness=14), opacity=.9, line=dict(width=1.5, color='#fff'))))
    mx = max(float(g.MP.max()), 1)
    fig.add_trace(go.Scatter(x=[0, mx], y=[0, mx], mode='lines', name='1 goal per match', line=dict(color='#94a3b8', dash='dot', width=1.5), hoverinfo='skip'))
    fig.add_trace(go.Scatter(x=[0, mx], y=[a, a + b * mx], mode='lines', name='Trend line', line=dict(width=2), hoverinfo='skip'))
    fig.update_layout(xaxis=dict(title='Matches played', rangemode='tozero'), yaxis=dict(title='Goals conceded', rangemode='tozero'),
                      legend=dict(orientation='h', y=1.08))
    return style(fig, 640), len(g), b

SUN_COLORS = {'League': '#7c3aed', 'Position': '#00c2a8', 'Age group': '#ff8a00'}

def sunburst(df, league='All'):
    d=df[(df.Age_group!='Unknown') & df.League.isin(LG)]
    if league!='All': d=d[d.League==league]
    ids,labels,parents,values,colors,custom,text_colors=[],[],[],[],[],[],[]
    for columns,depth in [(['League'],0),(['League','Pos'],1),(['League','Pos','Age_group'],2)]:
        for keys,value in d.groupby(columns,sort=True).size().items():
            keys=keys if isinstance(keys,tuple) else (keys,)
            label=POSN[keys[-1]] if depth==1 else keys[-1]
            ids.append('/'.join(keys)); labels.append(label)
            parents.append('/'.join(keys[:-1])); values.append(int(value))
            colors.append(list(SUN_COLORS.values())[depth]); text_colors.append('#14201b' if depth>0 else '#ffffff')
            custom.append(' · '.join(POSN.get(k,k) for k in keys)+f'<br>{value:,} player–club records')
    fig=go.Figure(go.Sunburst(ids=ids,labels=labels,parents=parents,values=values,
        branchvalues='total',maxdepth=3,leaf=dict(opacity=1),marker=dict(colors=colors,line=dict(color='#ffffff',width=2)),
        customdata=custom,textfont=dict(color=text_colors,size=12),insidetextorientation='radial',
        hovertemplate='%{customdata}<br>Parent share: %{percentParent:.1%}<extra></extra>'))
    return style(fig,720,margin=dict(l=8,r=8,t=8,b=8))

PAR_DIMS=[('Goals','Gls'),('Assists','Ast'),('xG','xG'),('Key passes','KP'),('Tackles','Tkl'),('Progressive passes','PrgP'),('Red cards','CrdR')]

def parallel_data(df,pos=ALLF,league='All',total=True):
    d=field(df,pos); d=d[d.Min>=900]
    if league!='All': d=d[d.League==league]
    rows=[]
    for _,p in d.iterrows():
        row={'name':p.Player,'squad':p.Squad,'lg':p.League,'pos':p.Pos,'min':int(p.Min)}
        for _,col in PAR_DIMS: row[col]=float(p[col] if total else p[col]/p.n90)
        rows.append(row)
    return rows

def parallel_html(rows,total=True):
    """Pure browser renderer; hesaplanan veri Python'dan gelir. Canvas hover + brushing + 5 slots."""
    payload=json.dumps(rows,ensure_ascii=False).replace('</',r'<\/')
    dims=json.dumps(PAR_DIMS)
    return (PARALLEL_TEMPLATE.replace('__PLAYERS__',payload).replace('__DIMS__',dims)
            .replace('__UNIT__','season totals' if total else 'per 90 minutes')
            .replace('__CANVAS_THEME__',canvas_theme_json()))

def reset_sunburst():
    st.session_state['sun_lg']='All'
    st.session_state['sun_reset']=st.session_state.get('sun_reset',0)+1

def pg_sunburst(p,gk):
    a,b=st.columns([3,1])
    league=a.selectbox('League',LGO,key='sun_lg')
    b.button('All leagues / Reset',on_click=reset_sunburst,use_container_width=True)
    legend([(f'{key} ring',color) for key,color in SUN_COLORS.items()])
    show(sunburst(p,league),key=f'sunburst_{st.session_state.get("sun_reset",0)}')
    st.caption('Inner ring: violet leagues · middle: turquoise positions · outer: orange age groups. Click a slice to zoom; click the centre or All leagues / Reset to return. Records with unknown age are excluded.')

def pg_parallel(p,gk):
    c=st.columns(3)
    pos=c[0].selectbox('Position',POSO,format_func=lambda x:POSN.get(x,x),key='par_pos')
    league=c[1].selectbox('League',LGO,key='par_lg')
    total=c[2].radio('Measure',['Season totals','Per 90 minutes'],horizontal=True,key='par_measure')=='Season totals'
    rows=parallel_data(p,pos,league,total)
    if not rows: st.info('No players match these filters.'); return
    html_frame(parallel_html(rows,total),height=900)
    st.caption(f'{len(rows):,} player–club records (900+ minutes). {"Season totals" if total else "Per 90 minutes"}. Hover to highlight a line. Drag on an axis to brush; click the axis to clear. Club → Player slots can highlight up to 5 players and remove them with None.')

def pg_goalkeepers(p,gk):
    c=st.columns(3)
    league=c[0].selectbox('League',LGO,key='gk_lg')
    mp=c[1].selectbox('Min. matches',[1,5,10,15,20],index=1,key='gk_min')
    color=c[2].radio('Colour',['Save %','League','PSxG+/−'],horizontal=True,key='gk_color')
    fig,n,b=gk_scatter(gk,mp,league,color)
    if n==0: st.info('No goalkeepers match these filters.'); return
    show(fig)
    st.caption(f'{n} goalkeeper–club records · marker size = saves. The line is a descriptive trend ({b:.2f} goals per extra match), not expected goals from a shot model. Team defence and playing time affect this comparison.')

PARALLEL_TEMPLATE = r'''<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;font:13px system-ui,sans-serif;color:#14201b;background:#fff}
#panel{padding:12px;border:1px solid #d6ded9;border-radius:12px}
#pickers{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:8px 0 12px}
.slot{padding:8px;background:#f2f5f3;border-radius:8px;min-width:0}.slot strong{display:block;margin-bottom:5px}
select{width:100%;padding:5px;margin:3px 0;border-radius:6px;border:1px solid #d6ded9;background:white;color:#14201b;font:12px system-ui}
button{border:1px solid #d6ded9;background:#f2f5f3;border-radius:6px;padding:5px 10px;cursor:pointer}
.leg{display:flex;flex-wrap:wrap;gap:8px 15px;margin:6px 0;font-size:12px;color:#5b6a62}.leg i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px}
#pl{min-width:0}#footer{font-size:12px;color:#5b6a62}#selectedlegend{margin-bottom:6px}
@media(max-width:720px){#pickers{grid-template-columns:repeat(3,minmax(0,1fr))}}
</style></head><body><div id="panel"><b>Highlight players · Club → Player</b> <button id="clear">Clear all players</button>
<div id="pickers"></div><div id="selectedlegend" class="leg"></div><div id="pl"></div><div id="footer"></div></div><script>
const P=__PLAYERS__, PAR_DIMS=__DIMS__;
const PCOL={DF:'#2563eb',MF:'#16a34a',FW:'#dc2626'};
const POSN={DF:'Defender',MF:'Midfielder',FW:'Forward'};
const slotColors=['#7c3aed','#e11d48','#0891b2','#d97706','#16a34a'];
const slots=Array(5).fill(null); let selected=new Set(),parCleanup=null;
const S={pos:'All outfield players'},ALLF='All outfield players';
const H=n=>n, nf=n=>n.toLocaleString('en-US'),fmt=(v,d=2)=>Number(v).toFixed(d);
const rgba=(h,a)=>{const v=h.replace('#','');return 'rgba('+[0,2,4].map(i=>parseInt(v.slice(i,i+2),16)).join(',')+','+a+')'};
const T=()=>(__CANVAS_THEME__);
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function lineColor(p){const i=slots.indexOf(p.name);return i>=0?slotColors[i]:PCOL[p.pos]}
function installPickers(arr,onchange){
 const box=document.getElementById('pickers'),clubs=[...new Set(arr.map(p=>p.squad))].sort();
 const players=[];
 const refresh=()=>{
   selected=new Set(slots.filter(Boolean));
   players.forEach((sel,i)=>[...sel.options].forEach(o=>o.disabled=Boolean(o.value&&selected.has(o.value)&&o.value!==slots[i])));
   const legend=document.getElementById('selectedlegend');legend.replaceChildren();
   slots.forEach((name,i)=>{if(!name)return;const span=document.createElement('span'),dot=document.createElement('i');dot.style.background=slotColors[i];span.append(dot,document.createTextNode(name));legend.appendChild(span)});
   onchange();
 };
 for(let i=0;i<5;i++){
  const div=document.createElement('div');div.className='slot';
  const title=document.createElement('strong');title.textContent='Player '+(i+1);title.style.color=slotColors[i];
  const club=document.createElement('select');club.setAttribute('aria-label','Club '+(i+1));club.add(new Option('Select club',''));
  clubs.forEach(name=>club.add(new Option(name,name)));
  const player=document.createElement('select');player.setAttribute('aria-label','Player '+(i+1));player.add(new Option('— None / remove —',''));player.disabled=true;players.push(player);
  club.onchange=()=>{slots[i]=null;player.replaceChildren(new Option('— None / remove —',''));arr.filter(p=>p.squad===club.value).sort((a,b)=>a.name.localeCompare(b.name)).forEach(p=>player.add(new Option(p.name,p.name)));player.disabled=!club.value;refresh()};
  player.onchange=()=>{slots[i]=player.value||null;refresh()};
  div.append(title,club,player);box.appendChild(div);
 }
 document.getElementById('clear').onclick=()=>{slots.fill(null);players.forEach(p=>p.value='');refresh()};
}
function niceStep(r) { const p = Math.pow(10, Math.floor(Math.log10(r))); const f = r / p; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p; }
function dPar(S, pl) {
  if (parCleanup) { parCleanup(); parCleanup = null; }
  const arr = P;
  const n = PAR_DIMS.length, vals = arr.map(p => PAR_DIMS.map(d => p[d[1]]));
  const maxes = PAR_DIMS.map((d, i) => Math.max(1, ...vals.map(v => v[i])));
  const brush = PAR_DIMS.map(() => null);
  pl.style.position = 'relative';
  pl.innerHTML = '<canvas style="display:block;width:100%;touch-action:pan-y;cursor:crosshair"></canvas><div style="position:absolute;pointer-events:none;display:none;background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:12px;line-height:1.45;box-shadow:0 4px 14px rgba(0,0,0,.25);z-index:5;max-width:240px"></div>';
  const cv = pl.firstChild, tip = pl.lastChild, ctx = cv.getContext('2d');
  let W = 0, Hh = 0, hover = -1, drag = null;
  const mL = 50, mR = 50, mT = 60, mB = 34;
  const xOf = i => mL + i * (W - mL - mR) / (n - 1);
  const yOf = (i, v) => mT + (1 - v / maxes[i]) * (Hh - mT - mB);
  const vOf = (i, y) => Math.max(0, Math.min(maxes[i], (1 - (y - mT) / (Hh - mT - mB)) * maxes[i]));
  const visible = k => brush.every((b, i) => !b || (vals[k][i] >= b[0] - 1e-9 && vals[k][i] <= b[1] + 1e-9));
  const pts = k => vals[k].map((v, i) => [xOf(i), yOf(i, v)]);

  function render() {
    const t = T(), dpr = window.devicePixelRatio || 1;
    W = pl.clientWidth; Hh = H(580);
    cv.width = W * dpr; cv.height = Hh * dpr; cv.style.height = Hh + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, Hh);
    const vis = arr.map((p, k) => visible(k));
    const path = (k) => { const q = pts(k); ctx.beginPath(); q.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); };
    // 1) filtered-out lines (very faint)
    ctx.lineWidth = 1; ctx.strokeStyle = rgba('#8a948f', .07);
    arr.forEach((p, k) => { if (!vis[k]) { path(k); ctx.stroke(); } });
    // 2) visible lines, coloured by position
    const dim = hover >= 0 || selected.size > 0;
    ['DF', 'MF', 'FW'].forEach(pos => {
      ctx.strokeStyle = rgba(PCOL[pos], dim ? .10 : .38); ctx.lineWidth = 1;
      arr.forEach((p, k) => { if (vis[k] && p.pos === pos && k !== hover) { path(k); ctx.stroke(); } });
    });
    // Secilen 1-5 oyuncu, diger oyuncularin uzerine ayri renklerde cizilir.
    arr.forEach((p,k) => {
      if (!vis[k] || !selected.has(p.name) || k === hover) return;
      path(k); ctx.strokeStyle = rgba(lineColor(p),.16); ctx.lineWidth=8; ctx.stroke();
      path(k); ctx.strokeStyle = lineColor(p); ctx.lineWidth=2.8; ctx.stroke();
    });
    // 3) axes
    PAR_DIMS.forEach((d, i) => {
      const x = xOf(i);
      ctx.strokeStyle = t.mut; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x, mT); ctx.lineTo(x, Hh - mB); ctx.stroke();
      ctx.fillStyle = t.fg; ctx.font = '600 12px Inter, system-ui, sans-serif'; ctx.textAlign = 'center'; ctx.fillText(d[0], x, mT - 22);
      ctx.fillStyle = t.mut; ctx.font = '10px Inter, system-ui, sans-serif';
      const st = niceStep(maxes[i] / 4);
      for (let v = 0; v <= maxes[i] + 1e-9; v += st) { const y = yOf(i, v); ctx.textAlign = 'right'; ctx.fillText(+v.toFixed(1) + '', x - 5, y + 3); ctx.beginPath(); ctx.moveTo(x - 3, y); ctx.lineTo(x + 3, y); ctx.stroke(); }
      if (brush[i]) { const y1 = yOf(i, brush[i][1]), y2 = yOf(i, brush[i][0]); ctx.fillStyle = rgba('#0b7a4b', .28); ctx.strokeStyle = '#0b9a5a'; ctx.lineWidth = 2; ctx.fillRect(x - 7, y1, 14, y2 - y1); ctx.strokeRect(x - 7, y1, 14, y2 - y1); }
    });
    if (drag) { const x = xOf(drag.i); ctx.fillStyle = rgba('#0b7a4b', .22); ctx.fillRect(x - 7, Math.min(drag.y0, drag.y1), 14, Math.abs(drag.y1 - drag.y0)); }
    // 4) hovered line: halo + glow
    if (hover >= 0) {
      const p = arr[hover], c = lineColor(p);
      ctx.save(); ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      path(hover); ctx.strokeStyle = rgba(c, .30); ctx.lineWidth = 10; ctx.stroke();
      ctx.shadowColor = c; ctx.shadowBlur = 18; path(hover); ctx.strokeStyle = c; ctx.lineWidth = 3.5; ctx.stroke();
      ctx.shadowBlur = 0; ctx.fillStyle = '#ffffff'; ctx.strokeStyle = c; ctx.lineWidth = 2;
      pts(hover).forEach(([x, y]) => { ctx.beginPath(); ctx.arc(x, y, 4, 0, 6.2832); ctx.fill(); ctx.stroke(); });
      ctx.restore();
    }
    const el = document.getElementById('parcnt'); if (el) el.textContent = nf(vis.filter(Boolean).length);
  }
  function nearest(mx, my) {
    let best = -1, bd = 10;
    for (let k = 0; k < arr.length; k++) {
      if (!visible(k) || (selected.size && !selected.has(arr[k].name))) continue;
      const q = pts(k);
      for (let j = 0; j < n - 1; j++) {
        const [x1, y1] = q[j], [x2, y2] = q[j + 1];
        if (mx < x1 - bd || mx > x2 + bd) continue;
        const dx = x2 - x1, dy = y2 - y1, tt = Math.max(0, Math.min(1, ((mx - x1) * dx + (my - y1) * dy) / (dx * dx + dy * dy)));
        const d = Math.hypot(mx - (x1 + tt * dx), my - (y1 + tt * dy));
        if (d < bd) { bd = d; best = k; }
      }
    }
    return best;
  }
  function showTip(k, mx, my) {
    if (k < 0) { tip.style.display = 'none'; return; }
    const p = arr[k];
    tip.innerHTML = `<b style="color:${PCOL[p.pos]}">${esc(p.name)}</b><br>${esc(p.squad)} · ${esc(p.lg)}<br>${POSN[p.pos]} · ${nf(p.min)} min<br>` + PAR_DIMS.map((d, i) => `${d[0]}: <b>${d[1] === 'xg' ? fmt(vals[k][i], 1) : vals[k][i]}</b>`).join(' · ');
    tip.style.display = 'block';
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    tip.style.left = Math.min(Math.max(4, mx + 14), W - tw - 4) + 'px';
    tip.style.top = Math.min(Math.max(4, my - th - 10), Hh - th - 4) + 'px';
  }
  const pos = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const axisAt = mx => { for (let i = 0; i < n; i++) if (Math.abs(mx - xOf(i)) < 12) return i; return -1; };
  cv.addEventListener('pointerdown', e => {
    const [mx, my] = pos(e), a = axisAt(mx);
    if (a >= 0 && my >= mT - 6 && my <= Hh - mB + 6) { drag = { i: a, y0: my, y1: my }; cv.setPointerCapture(e.pointerId); }
    else { hover = nearest(mx, my); render(); showTip(hover, mx, my); }
  });
  cv.addEventListener('pointermove', e => {
    const [mx, my] = pos(e);
    if (drag) { drag.y1 = my; render(); return; }
    if (e.pointerType === 'touch') return;
    const h = nearest(mx, my);
    if (h !== hover) { hover = h; render(); }
    showTip(hover, mx, my);
  });
  cv.addEventListener('pointerup', e => {
    if (!drag) return;
    const i = drag.i;
    if (Math.abs(drag.y1 - drag.y0) < 4) brush[i] = null;
    else { const a = vOf(i, drag.y0), b = vOf(i, drag.y1); brush[i] = [Math.min(a, b), Math.max(a, b)]; }
    drag = null; hover = -1; showTip(-1); render();
  });
  cv.addEventListener('pointerleave', () => { if (!drag) { hover = -1; showTip(-1); render(); } });
  const ro = new ResizeObserver(() => render()); ro.observe(pl);
  parCleanup = () => ro.disconnect();
  installPickers(arr,()=>{hover=-1;showTip(-1);render();});
  render();
  const lg = (S.pos === ALLF ? ['DF', 'MF', 'FW'] : [S.pos]).map(k => `<span><i style="background:${PCOL[k]}"></i>${POSN[k]}</span>`);
   return `<div class="leg">${lg.join('')}</div><b id="parcnt">${nf(arr.length)}</b> of ${nf(arr.length)} player–club records (900+ min, __UNIT__). Hover a line to highlight a player; drag along an axis to filter by range, click an axis to clear its filter.`;
}
document.getElementById('footer').innerHTML=dPar(S,document.getElementById('pl'));
</script></body></html>'''

PAGES=[
    Page('sunburst','Sunburst Chart','Sunburst Chart','Squad structure · League → position → age group. Each layer uses one colour.',pg_sunburst,4,2),
    Page('parallel','Parallel Coordinates Plot','Parallel Coordinates Plot','Player profiles · Hover, brush axes and compare up to five player–club records (900+ minutes).',pg_parallel,5,2),
    Page('goalkeepers','Scatter Plot','Scatter Plot','Goalkeeper analysis · Matches played versus goals conceded; size = saves, default colour = Save %.',pg_goalkeepers,6,2),
]
if __name__=='__main__':launch(__file__,PAGES,part=2)
