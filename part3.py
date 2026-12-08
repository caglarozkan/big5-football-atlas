"""PART 3 — Sankey Diagram · Radar Chart · Diverging Bar Chart."""
from html import escape
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from common import (AGE, AGEC, LG, LGO, LCOL, POSN, PCOL, POSO, ALLF, Page,
                    field, per, gcol, mix, rgba, style, show, legend,
                    gradient_css, player_picker, html_frame, launch)
from themes import current_theme
def _ratio(a, b):
    return lambda d: d[a] / d[b].clip(lower=1) * 100

RM = {
    'Tackles': (per('Tkl'), 0), 'Interceptions': (per('Int'), 0), 'Clearances': (per('Clr'), 0),
    'Aerial wins': (per('AerialWon'), 0), 'Blocks': (per('Blocks'), 0),
    'Duels': (lambda d: (d.Tkl + d.AerialWon + d.AerialLost) / d.n90, 0),
    'Take-ons won': (per('DribbleSucc'), 0), 'Completed passes': (per('PassCmp'), 0), 'Passes': (per('PassAtt'), 0),
    'Key passes': (per('KP'), 0), 'Yellow cards': (per('CrdY'), 1), 'Fouls': (per('Fls'), 1),
    'Avg. minutes': (lambda d: d.Min / d.MP.clip(lower=1), 0),
    'Goals conceded': (per('GA'), 1), 'Saves': (per('Saves'), 0), 'Save %': (lambda d: d.SavePct, 0),
    'Clean Sheet %': (lambda d: d.CS / d.MP.clip(lower=1) * 100, 0), 'PSxG+/−': (per('PSxG_plusminus'), 0),
    'Goals': (per('Gls'), 0), 'xG': (per('xG'), 0), 'Shots': (per('Sh'), 0), 'Shots on target': (per('SoT'), 0),
    'Assists': (per('Ast'), 0), 'xAG': (per('xAG'), 0), 'SCA': (per('SCA'), 0),
    'Progressive carries': (per('PrgC'), 0), 'Progressive passes': (per('PrgP'), 0),
    'Turnovers': (lambda d: (d.Dispossessed + d.Miscontrols) / d.n90, 1), 'Pass %': (_ratio('PassCmp', 'PassAtt'), 0),
    'Final-third touches': (per('TouchesAtt3rd'), 0),
}

SETS = {
    'Defensive': dict(rows=['Tackles', 'Interceptions', 'Clearances', 'Aerial wins', 'Blocks', 'Duels', 'Take-ons won', 'Completed passes', 'Passes', 'Key passes', 'Yellow cards', 'Fouls', 'Avg. minutes'],
                    radar=['Avg. minutes', 'Tackles', 'Interceptions', 'Clearances', 'Aerial wins', 'Blocks', 'Duels']),
    'Attacking': dict(rows=['Goals', 'xG', 'Shots', 'Shots on target', 'Assists', 'xAG', 'Key passes', 'SCA', 'Take-ons won', 'Progressive carries', 'Final-third touches', 'Turnovers', 'Avg. minutes'],
                  radar=['Goals', 'xG', 'Shots', 'xAG', 'Key passes', 'Take-ons won', 'Progressive carries', 'Final-third touches']),
    'Midfield / passing': dict(rows=['Passes', 'Completed passes', 'Pass %', 'Progressive passes', 'Key passes', 'SCA', 'Progressive carries', 'Tackles', 'Interceptions', 'Turnovers', 'Fouls', 'Avg. minutes'],
                            radar=['Passes', 'Pass %', 'Progressive passes', 'Key passes', 'Tackles', 'Interceptions', 'Progressive carries']),
    'Goalkeeper': dict(rows=['Goals conceded', 'Saves', 'Save %', 'Clean Sheet %', 'PSxG+/−', 'Pass %', 'Clearances', 'Avg. minutes'],
                   radar=['Save %', 'Goals conceded', 'Saves', 'Clean Sheet %', 'PSxG+/−', 'Pass %', 'Clearances']),
}

MEV = {'DF': 'Defensive', 'MF': 'Midfield / passing', 'FW': 'Attacking', 'GK': 'Goalkeeper'}

RC = ['#6b6666', '#e0b000', '#b01b0a']

def percentile(df, m):
    """Ayni lig + mevkideki (450+ dk) oyunculara gore percentile."""
    f, low = RM[m]
    v = f(df).replace([np.inf, -np.inf], np.nan)
    pool = df[df.Min >= 450]
    out = np.zeros(len(df))
    for (lg, pos), g in df.groupby(['League', 'Pos']):
        a = np.sort(v[pool[(pool.League == lg) & (pool.Pos == pos)].index].dropna().values)
        if not len(a):
            continue
        x = v[g.index].fillna(0).values
        lo, hi = np.searchsorted(a, x - 1e-9, 'left'), np.searchsorted(a, x + 1e-9, 'right')
        r = (lo + (hi - lo) / 2) / len(a) * 100
        out[df.index.get_indexer(g.index)] = 100 - r if low else r
    return out

def top3(df, mev):
    """Mevkinin en iyi 3 recordssu: >=1350 dk, radar metriklerinin ortalama percentilei."""
    radar = SETS[MEV[mev]]['radar']
    c = df[(df.Pos == mev) & (df.Min >= 1350)]
    score = sum(percentile(df, m) for m in radar) / len(radar)
    s = (pd_series(df, score)[c.index]).nlargest(3)
    return [(df.loc[i, 'Player'], v) for i, v in s.items()]

def pd_series(df, arr):
    import pandas as pd
    return pd.Series(arr, index=df.index)

def radar(df, names, mev):
    st = SETS[MEV[mev]]
    d = df.set_index('Player')
    fig = go.Figure()
    for i, n in enumerate(names):
        p = d.loc[[n]].reset_index()
        pc = [float(percentile(df, m)[df.index[df.Player == n][0]]) for m in st['radar']]
        raw = [float(RM[m][0](p).iloc[0]) for m in st['radar']]
        fig.add_trace(go.Scatterpolar(
            r=pc + pc[:1], theta=st['radar'] + st['radar'][:1], fill='toself', name=f"{n} ({p.Squad.iloc[0]})",
            line=dict(color=RC[i], width=2), fillcolor=rgba(RC[i], .22), customdata=raw + raw[:1],
            hovertemplate='%{theta}<br>percentile %{r:.0f}<br>value %{customdata:.2f}<extra>' + n + '</extra>'))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75, 100], showticklabels=False)),
                      legend=dict(orientation='h', y=-.08))
    return style(fig, 640)

def radar_table(df, names, mev):
    """Soldaki tablo: her satirin en iyisi recordsnun renginde isaretlenir."""
    st = SETS[MEV[mev]]
    d = df.set_index('Player')
    vals = {n: [float(RM[m][0](d.loc[[n]].reset_index()).iloc[0]) for m in st['rows']] for n in names}
    h = '<table style="width:100%;border-collapse:separate;border-spacing:3px;font-size:14px;text-align:center"><tr><th></th>'
    h += ''.join(f'<th style="color:{RC[i]};font-size:12px">{n.upper()}</th>' for i, n in enumerate(names)) + '</tr>'
    for j, m in enumerate(st['rows']):
        col = [vals[n][j] for n in names]
        best = min(col) if RM[m][1] else max(col)
        h += f'<tr><td style="text-align:left;font-weight:700;font-size:12px">{m.upper()}</td>'
        for i, v in enumerate(col):
            on = len(col) > 1 and max(col) != min(col) and v == best
            txt = f'{v:.0f}' if m in ('Avg. minutes',) else f'{v:.2f}'.rstrip('0').rstrip('.') if v else '0'
            h += f'<td style="padding:6px 2px;border-radius:4px;background:{RC[i] if on else "rgba(128,128,128,.10)"};color:{"#fff" if on else "inherit"}">{txt}</td>'
        h += '</tr>'
    return h + '</table>'

NATION_COLORS=['#2563eb','#e11d48','#16a34a','#d97706','#7c3aed','#0891b2','#a16207','#db2777','#4f46e5','#65a30d','#0f766e','#9333ea','#ea580c','#be123c','#0284c7','#15803d','#c026d3','#b45309','#475569','#1d4ed8']

def sankey(df,last='Age group',n=12):
    d=df[df.Nation!='UNK'].copy()
    if last=='Age group': d=d[d.Age_group!='Unknown']
    top=d.Nation.value_counts().head(n).index.tolist()
    d['N']=np.where(d.Nation.isin(top),d.Nation,'__')
    d['Last']=d.Age_group if last=='Age group' else d.Pos
    nat=top+['__']; last_keys=AGE if last=='Age group' else ['GK','DF','MF','FW']
    nat_names=d.drop_duplicates('Nation').set_index('Nation').Nation_label.to_dict()
    labels=[nat_names.get(code,code) for code in top]+['Other countries']+LG+[POSN.get(k,k) for k in last_keys]
    a,b=len(nat),len(LG)
    src,tgt,values,colors,custom=[],[],[],[],[]
    counts=np.zeros(len(labels),dtype=int)
    for (nation,league,group),count in d.groupby(['N','League','Last']).size().items():
        ni=nat.index(nation);li=a+LG.index(league);gi=a+b+last_keys.index(group)
        color=NATION_COLORS[ni%len(NATION_COLORS)] if nation!='__' else '#64748b'
        for source,target in [(ni,li),(li,gi)]:
            src.append(source);tgt.append(target);values.append(int(count));colors.append(rgba(color,.48))
            custom.append([labels[ni],league,POSN.get(group,group),int(count),color])
        for node in [ni,li,gi]: counts[node]+=int(count)
    node_colors=[NATION_COLORS[i%len(NATION_COLORS)] for i in range(len(top))]+['#64748b']+[LCOL[l] for l in LG]+[AGEC[k] if last=='Age group' else PCOL[k] for k in last_keys]
    fig=go.Figure(go.Sankey(arrangement='fixed',
        node=dict(label=labels,pad=14,thickness=20,color=node_colors,line=dict(width=1,color='#ffffff'),
                  customdata=counts.tolist(),hovertemplate='%{label}<br>%{customdata} player–club records<extra></extra>'),
        link=dict(source=src,target=tgt,value=values,color=colors,customdata=custom,
                  hovertemplate='%{customdata[0]} · %{customdata[1]} · %{customdata[2]}<br>%{value} player–club records<extra></extra>')))
    fig.update_layout(meta=dict(nation_count=a,league_count=b,node_colors=node_colors,link_colors=colors))
    return style(fig,700,margin=dict(l=10,r=10,t=16,b=16))

def sankey_html(fig):
    t=current_theme()
    script=SANKEY_SCRIPT.replace('#14201b',t['fg']).replace('#f2f5f3',t['panel_alt']).replace('#d6ded9',t['border'])
    return fig.to_html(full_html=True,include_plotlyjs=True,div_id='atlas-sankey',
        config={'displaylogo':False,'responsive':True},post_script=script)

def pg_sankey(p,gk):
    a,b=st.columns(2)
    last=a.radio('Final column',['Age group','Position'],horizontal=True,key='sankey_last')
    n=b.selectbox('Countries shown separately',[8,12,16,20],index=1,key='sankey_n')
    html_frame(sankey_html(sankey(p,last,n)),height=790)
    st.caption('Band width counts player–club records, not transfers. The same nationality colour continues through both stages. Click a nationality or league to focus it; faded links cannot show tooltips. Click again or Reset to clear.')

def pg_radar(p,gk):
    a,b=st.columns(2)
    pos=a.selectbox('Position',['DF','MF','FW','GK'],format_func=lambda x:POSN[x],key='radar_pos')
    mode=b.radio('Player selection',['Top 3 of the position','Pick manually'],horizontal=True,key='radar_mode')
    ranking=[]
    if mode.startswith('Top 3'):
        ranking=top3(p,pos); names=[name for name,_ in ranking]
    else:
        pool=p[(p.Min>=450)&(p.Pos==pos)]
        columns=st.columns(3);names=[]
        for i,col in enumerate(columns):
            with col: name=player_picker(pool,f'radar_{pos}_{i}',f'Player {i+1}',optional=True)
            if name and name not in names: names.append(name)
    if not names: st.info('Choose at least one player.'); return
    a,b=st.columns([.42,.58])
    a.markdown(radar_table(p,names,pos),unsafe_allow_html=True)
    with b: show(radar(p,names,pos))
    st.caption('Values are per 90 minutes (except pass %, clean sheet % and average minutes). Percentiles use the same league and position, with 450+ minutes. Lowest is better for cards, fouls, turnovers and goals conceded.')
    if ranking: st.caption('Automatic selection: highest average percentile across the selected radar metrics, among players with 1,350+ minutes. This is a metric-based selection, not an overall ranking. '+', '.join(f'{name} {score:.0f}th percentile' for name,score in ranking))

SANKEY_SCRIPT = r'''
const gd=document.getElementById('atlas-sankey'), data=gd.data[0], meta=gd.layout.meta;
const baseNode=meta.node_colors.slice(), baseLink=meta.link_colors.slice();
const labels=data.node.label, rows=data.link.customdata, src=data.link.source, tgt=data.link.target, values=data.link.value;
const toolbar=document.createElement('div');toolbar.style.cssText='display:flex;align-items:center;gap:12px;padding:8px 12px;font:13px system-ui;color:#14201b';
const reset=document.createElement('button');reset.textContent='Reset selection';reset.style.cssText='border:1px solid #d6ded9;background:#f2f5f3;border-radius:7px;padding:6px 12px;cursor:pointer';
const status=document.createElement('span');status.textContent='Click a nationality or league node to focus its links.';
toolbar.append(reset,status);gd.before(toolbar);let active=null;
const rgba=(hex,a)=>'rgba('+[0,2,4].map(i=>parseInt(hex.replace('#','').slice(i,i+2),16)).join(',')+','+a+')';
function matches(i){return !active||(active.kind==='nation'?rows[i][0]===active.label:rows[i][1]===active.label)}
function attach(){
 gd.querySelectorAll('.sankey-node').forEach((el,index)=>{
   el.style.cursor=index<meta.nation_count+meta.league_count?'pointer':'default';
   if(el.dataset.atlasBound)return;el.dataset.atlasBound='1';
   el.addEventListener('click',()=>{
     if(index>=meta.nation_count+meta.league_count)return;
     const next={kind:index<meta.nation_count?'nation':'league',label:labels[index]};
     active=active&&active.kind===next.kind&&active.label===next.label?null:next;update();
   });
 });
 gd.querySelectorAll('.sankey-link').forEach((el,i)=>{el.style.pointerEvents=matches(i)?'auto':'none'});
}
function update(){
 const mask=rows.map((_,i)=>matches(i)),nodes=new Set(),incoming=Array(labels.length).fill(0),outgoing=Array(labels.length).fill(0);
 mask.forEach((hit,i)=>{if(hit){nodes.add(src[i]);nodes.add(tgt[i]);outgoing[src[i]]+=values[i];incoming[tgt[i]]+=values[i]}});
 const counts=labels.map((_,i)=>Math.max(incoming[i],outgoing[i]));
 const nc=baseNode.map((c,i)=>!active||nodes.has(i)?c:rgba(c,.12));
 const lc=rows.map((row,i)=>rgba(row[4],mask[i]?(active ? .72 : .48):.025));
 status.textContent=active?'Focused: '+active.label+' · faded links do not show tooltips':'Click a nationality or league node to focus its links.';
 Plotly.restyle(gd,{'node.color':[nc],'node.customdata':[counts],'link.color':[lc]}).then(()=>{
   gd.querySelectorAll('.sankey-node').forEach((el,i)=>{const text=el.querySelector('.node-label');if(text)text.style.opacity=!active||nodes.has(i)?'1':'.22'});
   attach();
 });
}
reset.onclick=()=>{active=null;update()};attach();
'''
DM = {'A − xAG (assist difference)': (lambda d: d.Ast - d.xAG, 'Assists − xAG'),
      'G − xG (goal difference)': (lambda d: d.Gls - d.xG, 'Goals − xG'),
      '(G+A) − (xG+xAG)': (lambda d: d.Gls + d.Ast - d.xG - d.xAG, 'G+A − (xG+xAG)')}

def diverging(df, m='A − xAG (assist difference)', pos=ALLF, lg='All', min_min=900):
    f, lb = DM[m]
    d = field(df, pos)
    d = d[d.Min >= min_min]
    if lg != 'All':
        d = d[d.League == lg]
    d = d.assign(v=f(d)).sort_values('v', ascending=False)
    top, bot = d.head(10), d.iloc[10:].tail(10)
    rows = list(top.itertuples()) + [None] + list(bot.itertuples())
    y = [f'{o.Player} · {o.Squad}' if o else ' ' * (i + 1) for i, o in enumerate(rows)]
    fig = go.Figure(go.Bar(
        orientation='h', y=y, x=[o.v if o else None for o in rows],
        marker=dict(color=[('#0b9a5a' if o.v >= 0 else '#d93025') if o else 'rgba(0,0,0,0)' for o in rows]),
        text=[f'{o.v:+.1f}' if o else '' for o in rows], textposition='outside', cliponaxis=False,
        hovertext=[f'<b>{o.Player}</b><br>{o.Squad} · {POSN[o.Pos]}<br>{lb} {o.v:+.1f}<br>{o.Gls} goals, {o.Ast} assists · xG {o.xG:.1f} · xAG {o.xAG:.1f}<br>{o.Min:,.0f} min' if o else '' for o in rows],
        hoverinfo='text'))
    fig.update_layout(bargap=.22, xaxis=dict(title=lb, zeroline=True, zerolinewidth=2), yaxis=dict(autorange='reversed', showgrid=False),
                      annotations=[dict(text='▲ 10 furthest above expectation', xref='paper', yref='paper', x=1, y=1.03, xanchor='right', showarrow=False, font=dict(color='#0b9a5a', size=12)),
                                   dict(text='▼ 10 furthest below expectation', xref='paper', yref='paper', x=1, y=-.02, xanchor='right', yanchor='top', showarrow=False, font=dict(color='#d93025', size=12))])
    return style(fig, 700, margin=dict(l=230, r=60, t=30, b=50)), len(d)

def pg_diverging(p, gk):
    c=st.columns(4)
    metric=c[0].selectbox('Metric', list(DM), key='div_metric')
    pos=c[1].selectbox('Position',POSO,format_func=lambda x:POSN.get(x,x),key='div_pos')
    lg=c[2].selectbox('League',LGO,key='div_lg')
    mn=c[3].selectbox('Min. minutes',[450,900,1500,2000],index=1,key='div_min')
    fig,n=diverging(p,metric,pos,lg,mn)
    if n==0: st.info('No players match these filters.'); return
    show(fig)
    st.caption(f'Picked from {n:,} player–club records ({mn:,}+ minutes). Positive = more than expected. This is observed output versus expectation, not a prediction of future performance.')

PAGES=[
    Page('sankey','Sankey Diagram','Sankey Diagram','Nationality → league → age group/position. Click nationality or league nodes to focus connections.',pg_sankey,7,3),
    Page('radar','Radar Chart','Radar Chart','Player comparison · Position-specific values and percentiles for up to three players.',pg_radar,8,3),
    Page('diverging','Diverging Bar Chart','Diverging Bar Chart','Output versus expectation · Compare A−xAG, G−xG or combined differences.',pg_diverging,9,3),
]
if __name__=='__main__':launch(__file__,PAGES,part=3)
