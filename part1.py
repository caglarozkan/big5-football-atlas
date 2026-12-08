"""PART 1 — Treemap · Choropleth Map · Quadrant Chart."""
import re
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from common import (AGE, AGEC, LG, LGO, LCOL, POSN, PCOL, POSO, ALLF, Page,
                    field, per, gcol, mix, rgba, style, show, legend,
                    gradient_css, player_picker, html_frame, launch)
from themes import current_theme
def treemap(df, lg='All', size='Goals', min_goals=0):
    """Elle ayarlanabilen minimum gol filtresi; player-club kayitlari. Buyukluk = gol/G+A, renk = Goals - xG."""
    G = size == 'Goals'
    d = df[df.Gls >= min_goals]
    if lg != 'All':
        d = d[d.League == lg]
    d = d.assign(sz=d.Gls if G else d.Gls + d.Ast)
    d = d[d.sz > 0]
    unit = ' goals' if G else ' G+A'
    lgS, tmS = d.groupby('League').sz.sum(), d.groupby(['League', 'Squad']).sz.sum()
    ids, lab, par, val, col, txt, cd = ['root'], ['Big 5'], [''], [int(lgS.sum())], ['#334155'], [''], ['']
    for l, v in lgS.items():
        ids.append('L|' + l); lab.append(l); par.append('root'); val.append(int(v)); col.append(LCOL[l])
        txt.append(f'{int(v)}{unit}'); cd.append(f'{l} · {int(v)}{unit}')
    for (l, t), v in tmS.items():
        ids.append(f'T|{l}|{t}'); lab.append(t); par.append('L|' + l); val.append(int(v))
        col.append(mix(LCOL[l], '#000000', .38)); txt.append(f'{int(v)}{unit}'); cd.append(f'{t} · {int(v)}{unit}')
    for i, p in enumerate(d.itertuples()):
        diff = p.Gls - p.xG
        ids.append(f'P|{i}'); lab.append(p.Player); par.append(f'T|{p.League}|{p.Squad}'); val.append(int(p.sz)); col.append(gcol(diff))
        txt.append(f'{p.Gls} goals · xG {p.xG:.1f}<br>G−xG {diff:+.1f}' if G else
                   f'{p.Gls + p.Ast} G+A · {p.Gls} goals, {p.Ast} assists<br>G−xG {diff:+.1f}')
        cd.append(f'{p.Squad} · {p.Gls} goals, {p.Ast} assists ({p.Gls + p.Ast} G+A)<br>xG {p.xG:.1f} → G−xG {diff:+.1f}')
    fig = go.Figure(go.Treemap(
        ids=ids, labels=lab, parents=par, values=val, branchvalues='total', text=txt, customdata=cd,
        marker=dict(colors=col, line=dict(width=2, color='#ffffff')), textinfo='label+text',
        hovertemplate='<b>%{label}</b><br>%{customdata}<extra></extra>', pathbar=dict(visible=True), tiling=dict(pad=3)))
    return style(fig, 720, margin=dict(l=10, r=10, t=10, b=10)), len(d)

# Warm-to-purple palette with strictly decreasing luminance, including interpolated colours.
MAP_COLORS = ['#fde68a', '#fbbf24', '#fb923c', '#ef4444', '#be123c', '#a21b79', '#7b22ad', '#5b21b6']

REGIONS = {'World': 'world', 'Europe': 'europe', 'Africa': 'africa', 'South America': 'south america',
           'North America': 'north america', 'Asia': 'asia'}

def worldmap(df, region='world'):
    t = current_theme()
    colors = MAP_COLORS
    scale = [[i / (len(colors) - 1), color] for i, color in enumerate(colors)]
    border = mix(t['panel'], t['muted'], .18 if t['dark'] else .35)
    no_data = '#19283b' if t['dark'] else mix(t['panel'], t['muted'], .06)
    d = df[df.Nation_iso.notna()]
    loc, z, tx = [], [], []
    for iso, sub in d.groupby('Nation_iso'):
        n = len(sub)
        codes = sub.Nation.value_counts()
        trn = sub.drop_duplicates('Nation').set_index('Nation').Nation_label
        nm = 'United Kingdom' if len(codes) > 1 else trn.iloc[0]
        lgl = []
        for l in LG:
            q = sub[sub.League == l]
            if len(q):
                tp = ', '.join(re.sub(r' \(.*\)$', '', x) for x in q.sort_values('Min', ascending=False).Player.head(3))
                lgl.append(f"{l}: <b>{len(q)}</b> records ({tp}{', …' if len(q) > 3 else ''})")
        extra = ('<br>' + '<br>'.join(f'{trn[c]}: {k}' for c, k in codes.items())) if len(codes) > 1 else ''
        loc.append(iso); z.append(n)
        tx.append(f'<b>{nm}</b><br>{n} records{extra}<br><i>Leagues (3 players with most minutes)</i><br>' + '<br>'.join(lgl))
    fig = go.Figure(go.Choropleth(
        locations=loc, z=z, text=tx, zmin=0, zmax=max(z, default=1), colorscale=scale,
        marker_line_color=border, marker_line_width=.4,
        hovertemplate='%{text}<extra></extra>',
        colorbar=dict(title='Player–club records', tickformat=',d', thickness=14, len=.8)))
    fig.update_geos(scope='world', showframe=False, showcountries=True, countrycolor='#ffffff', landcolor='#e5e7eb',
                    bgcolor='rgba(0,0,0,0)', projection_type='natural earth' if region == 'world' else 'mercator')
    if region != 'world':
        lon, lat = REGION_BOUNDS[region]
        fig.update_geos(lonaxis_range=lon, lataxis_range=lat)
    fig = style(fig, 650, margin=dict(l=0, r=0, t=0, b=0))
    # Apply after the shared style so no-data land and borders stay low contrast.
    fig.update_geos(landcolor=no_data, countrycolor=border, countrywidth=.4,
                    coastlinecolor=border, coastlinewidth=.4)
    return fig

QN = [('High take-ons, low turnovers', '#0b9a5a'), ('High take-ons, high turnovers', '#f59e0b'), ('Low take-ons, low turnovers', '#2563eb'), ('Low take-ons, high turnovers', '#d93025')]

def quadrant(df, pos='All outfield players', lg='All', min_min=900, att=1):
    d = field(df, pos)
    d = d[(d.Min >= min_min) & (d.TakeOnsAtt / d.n90 >= att)]
    if lg != 'All':
        d = d[d.League == lg]
    if d.empty:
        return style(go.Figure()), 0, 0., 0.
    X, Y = (d.Dispossessed + d.Miscontrols) / d.n90, d.DribbleSucc / d.n90
    mx, my = float(X.median()), float(Y.median())
    x1, y1 = max(float(X.max()) * 1.06, 0.1), max(float(Y.max()) * 1.08, 0.1)
    q = np.where(Y > my, np.where(X > mx, 1, 0), np.where(X > mx, 3, 2))
    dist = np.hypot((X - mx) / max(mx, 1e-9), (Y - my) / max(my, 1e-9))
    fig = go.Figure()
    for i, (n, c) in enumerate(QN):
        m = q == i
        far = set(dist[m].nlargest(5).index)
        s = d[m]
        fig.add_trace(go.Scatter(
            x=X[m], y=Y[m], mode='markers+text', name=f'{n} ({m.sum()})', textposition='top center', textfont=dict(size=10),
            text=[p if k in far else '' for k, p in zip(s.index, s.Player)],
            marker=dict(size=8, color=c, opacity=.8, line=dict(width=1, color='#fff')),
            hovertext=[f'<b>{r.Player}</b><br>{r.Squad} · {POSN[r.Pos]}<br>Successful take-ons {Y[k]:.2f} /90<br>Turnovers {X[k]:.2f} /90<br>{r.Min:,.0f} min' for k, r in zip(s.index, s.itertuples())],
            hoverinfo='text'))
    boxes = [(0, my, mx, y1), (mx, my, x1, y1), (0, 0, mx, my), (mx, 0, x1, my)]
    shapes = [dict(type='rect', x0=a, y0=b, x1=c, y1=e, fillcolor=rgba(QN[i][1], .10), line=dict(width=0), layer='below') for i, (a, b, c, e) in enumerate(boxes)]
    shapes += [dict(type='line', x0=mx, x1=mx, y0=0, y1=y1, line=dict(dash='dash', width=1.5, color='#94a3b8')),
               dict(type='line', x0=0, x1=x1, y0=my, y1=my, line=dict(dash='dash', width=1.5, color='#94a3b8'))]
    ann = [dict(x=x, y=y, text=f'<b>{QN[i][0]}</b>', showarrow=False, xanchor=a, yanchor='top' if i < 2 else 'bottom', font=dict(color=QN[i][1], size=13))
           for i, (x, y, a) in enumerate([(0, y1, 'left'), (x1, y1, 'right'), (0, 0, 'left'), (x1, 0, 'right')])]
    fig.update_layout(shapes=shapes, annotations=ann, legend=dict(orientation='h', y=1.1),
                      xaxis=dict(title='Turnovers (miscontrols + dispossessions) /90', range=[0, x1]),
                      yaxis=dict(title='Successful take-ons /90', range=[0, y1]))
    return style(fig, 680), len(d), mx, my

REGION_BOUNDS = {
    'europe': ([-25, 45], [34, 72]), 'africa': ([-20, 55], [-36, 38]),
    'south america': ([-85, -33], [-57, 14]), 'north america': ([-170, -50], [5, 82]),
    'asia': ([25, 180], [-10, 82]),
}

def pg_treemap(p, gk):
    a,b,c = st.columns([1,1,1.3])
    lg = a.selectbox('League', LGO, key='tree_lg')
    minimum = b.number_input('Minimum goals', min_value=0, max_value=int(p.Gls.max()),
                             value=0, step=1, key='tree_min_goals')
    size = c.radio('Size', ['Goals', 'Goals + assists'], horizontal=True, key='tree_size')
    fig,n = treemap(p, lg, size, minimum)
    if n == 0:
        st.info('No players match these filters. Lower Minimum goals or change the league.')
        return
    st.markdown(f'<div style="height:12px;width:420px;max-width:100%;border-radius:6px;background:{gradient_css()}"></div>', unsafe_allow_html=True)
    st.caption('Tile colour: Goals − xG · −5 or less: below expectation · +5 or more: above expectation')
    show(fig)
    st.caption(f'{n} player–club records shown (minimum {minimum} goals). Zero-size records are omitted. These totals cover the displayed players. Click a league/team to zoom; use the pathbar to return.')

def pg_map(p, gk):
    region = st.radio('Region', list(REGIONS), horizontal=True, key='map_region')
    show(worldmap(p, REGIONS[region]))
    st.caption('Counts are player–club records, grouped by nationality. England, Scotland, Wales and Northern Ireland are combined as the United Kingdom. Muted neutral countries have no mapped records. The original yellow-to-purple scale darkens continuously to dark purple for the highest counts. Small territories may not be drawn.')

def pg_quadrant(p, gk):
    c=st.columns(4)
    pos=c[0].selectbox('Position',POSO,format_func=lambda x:POSN.get(x,x),key='quad_pos')
    lg=c[1].selectbox('League',LGO,key='quad_lg')
    mn=c[2].selectbox('Min. minutes',[450,900,1500],index=1,key='quad_min')
    att=c[3].selectbox('Min. take-on attempts /90',[0,1,2,3],index=1,key='quad_att')
    fig,n,mx,my=quadrant(p,pos,lg,mn,att)
    if n==0: st.info('No players match these filters.'); return
    show(fig)
    st.caption(f'{n:,} player–club records. Dashed lines: selected-group medians (turnovers {mx:.2f}, successful take-ons {my:.2f} /90). Labels describe these two metrics; they are not an overall player ranking.')

PAGES=[
    Page('treemap','Treemap','Treemap','Goal contribution · League → club → player; size = goals/G+A, colour = Goals − xG.',pg_treemap,1,1),
    Page('map','Choropleth Map','Choropleth Map','Player nationalities · Country colour encodes player–club record counts; hover for the league split.',pg_map,2,1),
    Page('quadrant','Quadrant Chart','Quadrant Chart','Dribbling profiles · Successful take-ons versus turnovers per 90 minutes; dashed lines are group medians.',pg_quadrant,3,1),
]
if __name__=='__main__':launch(__file__,PAGES,part=1)
