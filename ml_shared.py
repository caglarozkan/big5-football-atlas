"""Machine Learning ekranlari icin ortak model contract'i: ayni 17 feature, scaler ve cluster renkleri."""
import numpy as np
import pandas as pd
import streamlit as st
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from common import per

FEATS = {
    'xG': per('xG'), 'xAG': per('xAG'), 'Shots': per('Sh'), 'Key passes': per('KP'), 'SCA': per('SCA'),
    'Progressive passes': per('PrgP'), 'Progressive carries': per('PrgC'), 'Take-ons won': per('DribbleSucc'),
    'Tackles': per('Tkl'), 'Interceptions': per('Int'), 'Clearances': per('Clr'), 'Blocks': per('Blocks'),
    'Aerial wins': per('AerialWon'), 'Passes': per('PassAtt'), 'Final-third touches': per('TouchesAtt3rd'),
    'Crosses': per('Crs'), 'Pass %': lambda d: d.PassCmp / d.PassAtt.clip(lower=1) * 100,
}
SIG = {'Playmaking midfielder / full-back': ['Passes', 'Pass %', 'Progressive passes'],
       'Centre-back': ['Clearances', 'Blocks', 'Aerial wins'],
       'Creative winger / No. 10': ['xAG', 'Key passes', 'SCA'], 'Striker': ['xG', 'Shots'],
       'Ball-winning midfielder / full-back': ['Tackles', 'Interceptions'],
       'Dribbling winger / attacking full-back': ['Take-ons won', 'Progressive carries', 'Crosses']}
CCOL = ['#e4572e', '#2563eb', '#f2a900', '#7c3aed', '#16a34a', '#e11d8f']

@st.cache_data
def fit_profiles(df):
    """Unsupervised K-means/PCA. Similar-player finder ayni standardised matrix'i kullanir."""
    d = df[(df.Pos != 'GK') & (df.Min >= 900)].reset_index(drop=True).copy()
    x = pd.DataFrame({name: f(d) for name, f in FEATS.items()})
    if not np.isfinite(x.to_numpy()).all():
        raise ValueError('Non-finite ML features; check preprocessing.')
    z = StandardScaler().fit_transform(x)
    km = KMeans(n_clusters=6, n_init=10, random_state=42).fit(z)
    cent = pd.DataFrame(km.cluster_centers_, columns=x.columns)
    names = list(SIG)
    scores = np.array([[cent.loc[c, SIG[n]].mean() for n in names] for c in range(6)])
    rows, cols = linear_sum_assignment(-scores)
    cn = {int(i): names[j] for i, j in zip(rows, cols)}
    pca = PCA(2, random_state=42).fit(z)
    return dict(d=d, Z=z, cl=km.labels_, cn=cn, cent=cent, pc=pca.transform(z),
                var=pca.explained_variance_ratio_, load=pd.DataFrame(pca.components_, columns=x.columns))
