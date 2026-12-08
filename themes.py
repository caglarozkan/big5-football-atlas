"""Session bazli dashboard temalari; graph data ve semantic renkler degismez."""
import json
import streamlit as st

THEMES={
 'stadium':dict(label='Stadium',description='Fresh greens · matchday light',
     bg='#eef4f0',panel='#ffffff',panel_alt='#e7f0ea',fg='#152c23',muted='#526c60',
     accent='#087c52',on_accent='#ffffff',border='#ccddd2',grid='#e3ece6',dark=False,
     heading='"Arial",system-ui,sans-serif',font='Arial, system-ui, sans-serif',radius='20px',shadow='0 8px 28px #163b2310'),
 'midnight':dict(label='Midnight',description='Deep navy · luminous mint',
     bg='#0b1424',panel='#142238',panel_alt='#1b2e48',fg='#edf5ff',muted='#a7bcd3',
     accent='#5ce0bf',on_accent='#08291f',border='#304760',grid='#294058',dark=True,
     heading='"Arial",system-ui,sans-serif',font='Arial, system-ui, sans-serif',radius='16px',shadow='0 12px 36px #00000030'),
 'editorial':dict(label='Editorial',description='Warm paper · terracotta ink',
     bg='#f5eee3',panel='#fffaf2',panel_alt='#ece0cf',fg='#35291f',muted='#76614e',
     accent='#9b432a',on_accent='#ffffff',border='#d9c6af',grid='#eadfcf',dark=False,
     heading='Georgia,"Times New Roman",serif',font='Georgia, serif',radius='5px',shadow='4px 4px 0 #ddcbb4'),
 'glacier':dict(label='Glacier',description='Cool blue · clean geometry',
     bg='#edf3fc',panel='#ffffff',panel_alt='#e2ecfb',fg='#172e51',muted='#526b8e',
     accent='#245bd7',on_accent='#ffffff',border='#ccdaef',grid='#e1eaf7',dark=False,
     heading='"Arial",system-ui,sans-serif',font='Arial, system-ui, sans-serif',radius='12px',shadow='0 8px 28px #245bd712'),
}


def current_theme():
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    if get_script_run_ctx(suppress_warning=True) is None:return THEMES['stadium']
    return THEMES.get(st.session_state.get('atlas_theme','stadium'),THEMES['stadium'])


def theme_css(t):
    """Scope styles to the app; native menus also live in body-level portals."""
    return '''<style>
    :root{--atlas-bg:BG;--atlas-panel:PANEL;--atlas-soft:SOFT;--atlas-fg:FG;--atlas-muted:MUTED;--atlas-accent:ACCENT;--atlas-border:BORDER;--atlas-on:ON}
    .stApp{background:BG;color:FG}
    [data-testid=stHeader]{background:BG;color:FG}
    .block-container{max-width:1360px;padding-top:2rem;padding-bottom:3rem}
    .stApp h1,.stApp h2,.stApp h3{font-family:HEADING;letter-spacing:-.035em;color:FG}
    .stApp h1{font-size:2.1rem!important;font-weight:750;line-height:1.1}
    .stApp h3{font-size:1.65rem!important;margin-top:.5rem}
    .stApp p,.stApp label{color:FG}
    .stApp [data-testid=stCaptionContainer] p{color:MUTED;line-height:1.6}
    .stApp a{color:ACCENT}
    .atlas-eyebrow{font:600 .72rem Arial,sans-serif;letter-spacing:.18em;color:ACCENT;margin-bottom:.6rem}
    .atlas-subtitle{color:MUTED;font-size:.92rem;margin-top:.3rem}
    .atlas-swatch{display:inline-block;width:20px;height:8px;border-radius:3px;margin-right:5px}
    .atlas-summary{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:12px 0 24px}
    .atlas-stat{background:PANEL;border:1px solid BORDER;border-radius:RADIUS;padding:15px 20px;box-shadow:SHADOW;border-top:3px solid ACCENT}
    .atlas-stat strong{font:700 1.5rem HEADING;letter-spacing:-.02em;color:FG}
    .atlas-stat span{display:block;color:MUTED;font-size:.77rem;margin-top:3px;letter-spacing:.03em}
    .st-key-chart_navigation,.st-key-workspace_navigation{padding:10px 12px;background:PANEL;border:1px solid BORDER;border-radius:RADIUS}
    .st-key-chart_navigation{margin-bottom:14px}
    .st-key-chart_navigation [role=radiogroup],.st-key-workspace_navigation [role=radiogroup]{gap:6px;flex-wrap:wrap}
    .st-key-chart_navigation label[data-testid=stRadioOption],.st-key-workspace_navigation label[data-testid=stRadioOption],
    .st-key-chart_navigation label[data-baseweb=radio],.st-key-workspace_navigation label[data-baseweb=radio]{border:1px solid transparent;border-radius:8px;padding:7px 14px;margin:0;background:transparent;cursor:pointer}
    .st-key-chart_navigation label[data-testid=stRadioOption]>div>div:first-child,.st-key-workspace_navigation label[data-testid=stRadioOption]>div>div:first-child,
    .st-key-chart_navigation label[data-baseweb=radio]>div:first-child,.st-key-workspace_navigation label[data-baseweb=radio]>div:first-child{display:none}
    .st-key-chart_navigation label:has(input:checked){background:SOFT!important;border-color:ACCENT!important}
    .st-key-workspace_navigation label:has(input:checked){background:ACCENT!important}
    .st-key-workspace_navigation label:has(input:checked) p{color:ON!important}
    .st-key-chart_navigation label p,.st-key-workspace_navigation label p{font-size:.86rem;white-space:nowrap;font-weight:550;color:FG}
    [data-testid=stPlotlyChart]{background:PANEL;border:1px solid BORDER;border-radius:RADIUS;overflow:hidden;box-shadow:SHADOW}
    .atlas-legend{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:.85rem;color:MUTED;margin:8px 0}
    .atlas-legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px}
    .stApp input,.stApp textarea{color:FG!important;background:PANEL!important;caret-color:ACCENT}
    [data-testid=stSelectbox] [role=combobox], [data-testid=stSelectbox] [data-baseweb=select]>div{background:PANEL!important;color:FG!important;border-color:BORDER!important;border-radius:9px!important}
    [data-testid=stSelectbox] .react-aria-ComboBox [role=group]{background:PANEL!important;border-color:BORDER!important;border-radius:9px}
    [data-testid=stSelectbox] .react-aria-ComboBox button{background:PANEL!important;color:MUTED!important;border:0}
    [data-testid=stHeader] button{color:FG!important}
    [data-testid=stSelectbox] svg{color:MUTED}
    [role=listbox],[role=option]{background:PANEL!important;color:FG!important}
    [role=option][aria-selected=true],[role=option]:hover{background:SOFT!important}
    .stApp [data-testid^=stBaseButton-secondary]{background:PANEL;color:FG;border:1px solid BORDER;border-radius:9px}
    .stApp [data-testid^=stBaseButton-secondary]:hover{border-color:ACCENT;color:ACCENT}
    .stApp [role=slider]{background:ACCENT!important;border-color:ACCENT!important}
    .stApp [data-testid=stWidgetLabel] p{color:FG;font-size:.83rem}
    .stApp [data-testid=stCheckbox] label:has(input:checked)>div:first-of-type{background:ACCENT!important;border-color:ACCENT!important}
    .stApp [data-testid=stCheckbox] label:has(input:checked) svg polyline{stroke:ON!important}
    .stApp [data-testid=stSlider] [role=group]>div[data-orientation=horizontal]{background:SOFT!important}
    .stApp [data-testid=stSlider] [role=group]>div[data-orientation=horizontal]>div:first-child{background:ACCENT!important}
    .stApp [data-testid=stSlider] div:has(>div>input[type=range]){background:ACCENT!important;border-color:ACCENT!important}
    .stApp [data-testid=stSliderThumbValue] p{color:FG!important}
    .stApp label[data-testid=stRadioOption]:has(input:checked)>div>div:first-child{background:ACCENT!important;border-color:ACCENT!important}
    .atlas-page-note{font:.74rem Arial,sans-serif;letter-spacing:.12em;color:MUTED;text-transform:uppercase;margin:18px 0 4px}
    @media(max-width:700px){.atlas-summary{gap:7px}.atlas-stat{padding:10px}.atlas-stat strong{font-size:1.2rem}.block-container{padding-top:1.3rem}.stApp h1{font-size:1.7rem!important}}
    </style>'''.replace('HEADING',t['heading']).replace('RADIUS',t['radius']).replace('SHADOW',t['shadow']).replace('BORDER',t['border']).replace('PANEL',t['panel']).replace('ACCENT',t['accent']).replace('MUTED',t['muted']).replace('SOFT',t['panel_alt']).replace('ON',t['on_accent']).replace('BG',t['bg']).replace('FG',t['fg'])


def themed_html(source):
    t=current_theme()
    css=f'''<style>:root{{--card:{t['panel']};--fg:{t['fg']};--line:{t['border']}}}
    html,body{{background:{t['panel']}!important;color:{t['fg']}!important}}
    #panel{{background:{t['panel']};border-color:{t['border']}!important;border-radius:{t['radius']}}}
    .slot{{background:{t['panel_alt']}!important}}
    select,button{{background:{t['panel']}!important;color:{t['fg']}!important;border-color:{t['border']}!important}}
    .leg,#footer{{color:{t['muted']}!important}}
    </style>'''
    if '</head>' in source:return source.replace('</head>',css+'</head>',1)
    return css+source


def canvas_theme_json():
    t=current_theme()
    return json.dumps(dict(fg=t['fg'],mut=t['muted'],grid=t['grid'],card=t['panel'],line=t['border']))


def themed_table(df):
    """Cell colours follow the selected session theme, including canvas-backed tables."""
    t=current_theme()
    st.dataframe(df.style.set_properties(**{'background-color':t['panel'],'color':t['fg']}),hide_index=True)
