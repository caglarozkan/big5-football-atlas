"""Ortak shell, veri contract'i ve stil. Grafik + controls: part1/2/3.py; ML: ml_charts.py."""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from themes import THEMES, current_theme, theme_css, themed_html
import os
import sys
import json
import numpy as np
import pandas as pd
import streamlit as st
from user_guide import quick_start, chart_guide

ROOT = Path(__file__).resolve().parent
LG = ['Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1']
LCOL = dict(zip(LG, ['#7c3aed', '#f97316', '#2563eb', '#dc2626', '#0d9488']))
POSN = {'GK': 'Goalkeeper', 'DF': 'Defender', 'MF': 'Midfielder', 'FW': 'Forward'}
PCOL = {'GK': '#f59e0b', 'DF': '#2563eb', 'MF': '#16a34a', 'FW': '#dc2626'}
AGE = ['21 and under', '22–25', '26–29', '30+']
AGEC = dict(zip(AGE, ['#22c55e', '#06b6d4', '#f59e0b', '#ef4444']))
LGO = ['All'] + LG
ALLF = 'All outfield players'
POSO = [ALLF, 'FW', 'MF', 'DF']
GS = [(-5, '#8b0f1a'), (-2.5, '#e8462b'), (-1, '#ff9f1c'), (0, '#ffd60a'), (1, '#a3d94f'), (2.5, '#12a36e'), (5, '#2f5fd0')]

@dataclass(frozen=True)
class Page:
    id: str
    label: str
    title: str
    description: str
    render: Callable
    order: int
    part: int | str

@st.cache_data
def load_data():
    """preprocess.py ciktisi; n90 = sezonun 90-dakika esdegeri. Her satir bir player-club record."""
    data_dir = ROOT / 'data'
    p = pd.read_csv(data_dir / 'players_clean.csv')
    gk = pd.read_csv(data_dir / 'goalkeepers_clean.csv')
    missing = {'Player', 'Squad', 'League', 'Pos', 'Min', 'CrdY', 'CrdR'} - set(p.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}. Run python preprocess.py to regenerate the CSVs.')
    if not p.Player.is_unique or not gk.Player.is_unique:
        raise ValueError('Player identifiers must be unique. Run python preprocess.py.')
    p = p.merge(gk[['Player', 'GA', 'Saves', 'SavePct', 'CS', 'PSxG_plusminus']], on='Player', how='left', validate='one_to_one')
    p['n90'] = p.Min.clip(lower=1) / 90
    gk['n90'] = gk.Min.clip(lower=1) / 90
    p['Age_group'] = p.Age_group.replace({'21 ve altı': AGE[0], 'Bilinmiyor': 'Unknown'})
    nations = json.loads((ROOT / 'data' / 'nations.json').read_text(encoding='utf-8'))
    p['Nation_label'] = p.Nation.map(lambda code: nations.get(code, {}).get('n', code))
    return p, gk

def field(df, pos=ALLF):
    return df[df.Pos != 'GK'] if pos == ALLF else df[df.Pos == pos]

def per(column):
    return lambda d: d[column] / d.n90

def rgb(h):
    return [int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]

def rgba(h, opacity):
    return 'rgba(%d,%d,%d,%s)' % (*rgb(h), opacity)

def mix(a, b, t):
    return '#%02x%02x%02x' % tuple(round(i + (j - i) * t) for i, j in zip(rgb(a), rgb(b)))

def gcol(value):
    value = float(np.clip(value, -5, 5))
    for (a, ca), (b, cb) in zip(GS, GS[1:]):
        if value <= b:
            return mix(ca, cb, (value - a) / (b - a))
    return GS[-1][1]

def gradient_css():
    return 'linear-gradient(90deg,' + ','.join(f'{c} {(a + 5) * 10}%' for a, c in GS) + ')'

def style(fig, height=650, **kwargs):
    t=current_theme()
    kwargs.setdefault('margin',dict(l=56,r=24,t=28,b=52))
    fig.update_layout(template='plotly_dark' if t['dark'] else 'plotly_white',height=height,hovermode='closest',
        paper_bgcolor=t['panel'],plot_bgcolor=t['panel'],font=dict(family=t['font'],color=t['fg'],size=12),
        hoverlabel=dict(bgcolor=t['panel_alt'],bordercolor=t['border'],font=dict(color=t['fg'])),**kwargs)
    fig.update_xaxes(gridcolor=t['grid'],zerolinecolor=t['border'],tickfont_color=t['muted'],title_font_color=t['fg'])
    fig.update_yaxes(gridcolor=t['grid'],zerolinecolor=t['border'],tickfont_color=t['muted'],title_font_color=t['fg'])
    if any(trace.type=='scatterpolar' for trace in fig.data):
        fig.update_polars(bgcolor=t['panel'],radialaxis_gridcolor=t['grid'],angularaxis_gridcolor=t['grid'],angularaxis_tickfont_color=t['fg'])
    if any(trace.type=='scatter3d' for trace in fig.data):fig.update_scenes(bgcolor=t['panel'])
    if any(trace.type=='choropleth' for trace in fig.data):
        fig.update_geos(bgcolor=t['panel'],landcolor=t['grid'],countrycolor=t['panel'])
    return fig

def show(fig, key=None):
    st.plotly_chart(fig, theme=None, key=key, config={'displaylogo': False, 'responsive': True,
                    'modeBarButtonsToRemove': ['lasso2d', 'select2d'], 'topojsonURL': '/app/static/'})

def html_frame(source, height):
    """Guncel Streamlit iframe API; eski desteklenen surumler icin fallback."""
    source=themed_html(source)
    if hasattr(st, 'iframe'):
        st.iframe(source, height=height)
    else:
        import streamlit.components.v1 as components
        components.html(source, height=height, scrolling=False)

def legend(items):
    from html import escape
    st.markdown('<div class="atlas-legend">' + ''.join(
        f'<span><i style="background:{c}"></i>{escape(label)}</span>' for label, c in items) + '</div>', unsafe_allow_html=True)

def player_picker(df, key, label='Player', default=None, optional=False):
    """Her manuel oyuncu seciminde gorunur Club -> Player sirasi."""
    clubs = sorted(df.Squad.unique())
    if not clubs:
        st.info('No eligible players.')
        return None
    default_club = df.loc[df.Player == default, 'Squad']
    index = clubs.index(default_club.iloc[0]) if len(default_club) else 0
    club = st.selectbox(f'{label} · Club', clubs, index=index, key=f'{key}_club')
    names = sorted(df.loc[df.Squad == club, 'Player'])
    options = [None] + names if optional else names
    index = options.index(default) if default in options else 0
    return st.selectbox(label, options, index=index, key=f'{key}_player',
                        format_func=lambda x: '— None / remove —' if x is None else x)

def start_server(script, options=None):
    """Standart PyCharm Run da Streamlit server'ini acar."""
    options = list(options or [])
    if not any(a.startswith('--server.headless') for a in options):
        options.insert(0, '--server.headless=false')
    os.chdir(ROOT)
    os.execv(sys.executable, [sys.executable, '-m', 'streamlit', 'run', str(Path(script).resolve()),
                             '--server.address=127.0.0.1', *options])

def launch(script, pages, part=None):
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    if get_script_run_ctx(suppress_warning=True) is None:
        start_server(script, sys.argv[1:])
    render_dashboard(pages, part)

WORKSPACES={1:'Part 1',2:'Part 2',3:'Part 3','ML':'Machine Learning'}


def render_dashboard(pages, part=None):
    st.set_page_config(page_title='Big 5 Football Atlas',page_icon='⚽',layout='wide')
    if 'atlas_theme' not in st.session_state:
        requested_theme=st.query_params.get('theme','stadium')
        st.session_state['atlas_theme']=requested_theme if requested_theme in THEMES else 'stadium'
    t=current_theme()
    st.markdown(theme_css(t),unsafe_allow_html=True)
    left, right = st.columns([3, 1], vertical_alignment="center")
    with left:
        st.markdown('<div class="atlas-eyebrow">FOOTBALL / DATA EXPLORER</div>',unsafe_allow_html=True)
        st.title('Big 5 Football Atlas')
        st.markdown('<div class="atlas-subtitle">2024/25 season · Explore the game, one chart at a time.</div>',unsafe_allow_html=True)
    with right:
        selected_theme=st.selectbox('Theme',list(THEMES),format_func=lambda key:THEMES[key]['label'],key='atlas_theme')
        st.caption(t['description'])
    st.query_params['theme']=selected_theme
    try:p,gk=load_data()
    except (OSError,ValueError) as exc:
        st.error(str(exc));st.code('python preprocess.py');st.stop()
    st.markdown(f'<div class="atlas-summary"><div class="atlas-stat"><strong>{len(p):,}</strong><span>PLAYER–CLUB RECORDS</span></div>'
                f'<div class="atlas-stat"><strong>{p.Squad.nunique()}</strong><span>CLUBS</span></div>'
                '<div class="atlas-stat"><strong>5</strong><span>EUROPEAN LEAGUES</span></div></div>',unsafe_allow_html=True)
    quick_start()
    pages=sorted(pages,key=lambda page:page.order)
    requested=st.query_params.get('chart')
    scope=part or 'all'
    visible={page.id:page for page in pages}
    chart_key=f'atlas_page_{scope}'
    if chart_key not in st.session_state:
        st.session_state[chart_key]=requested if requested in visible else next(iter(visible))
    if st.session_state[chart_key] not in visible:st.session_state[chart_key]=next(iter(visible))
    st.markdown(f'<div class="atlas-page-note">CHARTS / {len(visible)} visualizations</div>',unsafe_allow_html=True)
    with st.container(key='chart_navigation'):
        selected=st.radio('Chart type',list(visible),format_func=lambda value:visible[value].label,
                          horizontal=True,label_visibility='collapsed',key=chart_key)
    page=visible[selected]
    st.query_params['chart']=page.id
    st.subheader(page.title)
    st.caption(page.description)
    chart_guide(page.id)
    page.render(p,gk)
