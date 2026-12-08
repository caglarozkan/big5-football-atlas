"""MACHINE LEARNING — PCA Scatter Plot · 3D Network Diagram.
P1/P2/P3'ten bagimsiz ekranlar; ortak model ml_shared.py icindedir.
"""
from html import escape
import networkx as nx
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from common import (AGE, AGEC, LG, LGO, LCOL, POSN, PCOL, POSO, ALLF, Page,
                    field, per, gcol, mix, rgba, style, show, legend,
                    gradient_css, player_picker, html_frame, launch)
from themes import current_theme, themed_table
from ml_shared import fit_profiles, CCOL, SIG
def similar(ml,name,k=10,league='All'):
    d=ml['d']
    found=d.index[d.Player==name]
    if not len(found): return None
    i=int(found[0]); z=ml['Z']
    den=np.linalg.norm(z,axis=1)*np.linalg.norm(z[i])
    scores=np.divide(z@z[i],den,out=np.zeros(len(d)),where=den>0)
    eligible=(d.index!=i) & ((d.League==league) if league!='All' else np.ones(len(d),dtype=bool))
    candidates=np.flatnonzero(eligible)
    ix=candidates[np.argsort(-scores[candidates])[:k]]
    return i,ix,scores[ix]

def similar_network_data(ml,name,k=10,league='All',threshold=.75,neighbour_links=True):
    """17 feature uzerinde cosine similarity; Top K + threshold, sonra seyrek neighbour edges."""
    result=similar(ml,name,k,league)
    if result is None: return None
    query,indices,scores=result
    keep=np.asarray(scores)>=threshold
    indices,scores=indices[keep],np.clip(scores[keep],-1.,1.)
    ids=[query]+[int(i) for i in indices]
    vectors=ml['Z'][ids]
    norms=np.linalg.norm(vectors,axis=1,keepdims=True)
    unit=np.divide(vectors,norms,out=np.zeros_like(vectors),where=norms>0)
    pairwise=np.clip(unit@unit.T,-1.,1.)
    edges=[(query,int(i),float(score),True) for i,score in zip(indices,scores)]
    if neighbour_links:
        pairs=set()
        for a in range(1,len(ids)):
            candidates=[b for b in range(1,len(ids)) if a!=b and pairwise[a,b]>=threshold]
            for b in sorted(candidates,key=lambda b:(-pairwise[a,b],ids[b]))[:2]:
                pairs.add(tuple(sorted((a,b))))
        edges.extend((ids[a],ids[b],float(pairwise[a,b]),False) for a,b in sorted(pairs))
    graph=nx.Graph()
    graph.add_nodes_from(ids)
    graph.add_weighted_edges_from((a,b,max(score,.01)) for a,b,score,_ in edges)
    positions=nx.spring_layout(graph,dim=3,seed=42,weight='weight',iterations=150)
    origin=positions[query].copy()
    positions={i:point-origin for i,point in positions.items()}
    scale=max((np.linalg.norm(point) for point in positions.values()),default=1.) or 1.
    positions={i:point/scale for i,point in positions.items()}
    return dict(query=query,ids=ids,edges=edges,positions=positions,
                scores={query:1.,**{int(i):float(score) for i,score in zip(indices,scores)}},threshold=threshold)

def similar_network_fig(ml,network,labels=True,view_revision=0):
    d=ml['d'];q=network['query'];pos=network['positions'];fig=go.Figure()
    for a,b,score,is_query in network['edges']:
        midpoint=(pos[a]+pos[b])/2
        xyz=np.stack([pos[a],midpoint,pos[b]])
        width=1.3+4.7*np.clip((score-network['threshold'])/max(1-network['threshold'],.01),0,1)
        colour=current_theme()['accent'] if is_query else current_theme()['muted']
        tip=f'{escape(d.Player[a])} ↔ {escape(d.Player[b])}<br>Cosine similarity: {score:.3f}'
        fig.add_trace(go.Scatter3d(x=xyz[:,0],y=xyz[:,1],z=xyz[:,2],mode='lines+markers',
            line=dict(color=colour,width=float(width)),marker=dict(size=[0,2.5,0],color=colour),
            opacity=.85 if is_query else .35,showlegend=False,name='Similarity edge',
            hovertext=[tip]*3,hoverinfo='text',meta=dict(kind='edge',source=a,target=b,similarity=score)))
    def add_nodes(ids,label,colour,selected=False):
        xyz=np.stack([pos[i] for i in ids])
        tips=[f'<b>{escape(d.Player[i])}</b><br>{escape(d.Squad[i])} · {d.League[i]} · {POSN[d.Pos[i]]}'
              f'<br>Cluster: {ml["cn"][int(ml["cl"][i])]}'
              + ('<br>Selected player' if selected else f'<br>Similarity to {escape(d.Player[q])}: {network["scores"][i]:.3f}') for i in ids]
        fig.add_trace(go.Scatter3d(x=xyz[:,0],y=xyz[:,1],z=xyz[:,2],mode='markers+text',name=label,
            text=[d.Player[i] if labels or selected else '' for i in ids],textposition='top center',textfont=dict(size=11),
            marker=dict(size=15 if selected else 8,color=colour,symbol='diamond' if selected else 'circle',
                        line=dict(color=current_theme()['fg'] if selected else current_theme()['panel'],width=3 if selected else 1)),
            hovertext=tips,hoverinfo='text',customdata=ids,meta=dict(kind='nodes',selected=selected)))
    for cluster in range(6):
        ids=[i for i in network['ids'][1:] if int(ml['cl'][i])==cluster]
        if ids:
            label=ml['cn'][cluster];add_nodes(ids,label,CCOL[list(SIG).index(label)])
    label=ml['cn'][int(ml['cl'][q])]
    add_nodes([q],f'Selected: {d.Player[q]}',CCOL[list(SIG).index(label)],True)
    axis=dict(visible=False,showbackground=False,showgrid=False,zeroline=False)
    fig.update_layout(scene=dict(xaxis=axis,yaxis=axis,zaxis=axis,aspectmode='cube',dragmode='orbit',
                      bgcolor=current_theme()['panel'],camera=dict(eye=dict(x=1.5,y=1.5,z=.9))),
                      uirevision=f'similar-{d.Player[q]}-{view_revision}',legend=dict(orientation='h',y=-.03,font=dict(size=11)))
    return style(fig,680,margin=dict(l=5,r=5,t=10,b=100))

def similar_ranking(ml,network):
    d=ml['d'];rows=[]
    for rank,i in enumerate(network['ids'][1:],1):
        rows.append({'Rank':rank,'Player':d.Player[i],'Club':d.Squad[i],'League':d.League[i],
                     'Position':POSN[d.Pos[i]],'Similarity':network['scores'][i],
                     'Cluster':ml['cn'][int(ml['cl'][i])]})
    return pd.DataFrame(rows,columns=['Rank','Player','Club','League','Position','Similarity','Cluster'])

def pg_similar(p,gk):
    ml=fit_profiles(p);d=ml['d']
    c=st.columns([2,1,1])
    with c[0]:name=player_picker(d,'similar','Player',default='Cole Palmer')
    k=c[1].selectbox('Results',[5,10,15,20,25],index=1,key='similar_k')
    league=c[2].selectbox('Search in',LGO,key='similar_lg')
    c=st.columns([2,2,1])
    threshold=c[0].slider('Minimum similarity',0.,1.,.75,.05,key='similar_threshold')
    links=c[1].checkbox('Show neighbour connections',value=True,key='similar_neighbours')
    labels=c[1].checkbox('Show player labels',value=True,key='similar_labels')
    if c[2].button('Reset 3D view',key='similar_reset'):
        st.session_state['similar_view']=st.session_state.get('similar_view',0)+1
    network=similar_network_data(ml,name,k,league,threshold,links)
    if network is None:st.info('Choose an eligible player.');return
    show(similar_network_fig(ml,network,labels,st.session_state.get('similar_view',0)),key='similar_3d_network')
    n=len(network['ids'])-1
    st.caption(f'{n} of up to {k} results pass similarity ≥ {threshold:.2f} · {len(network["edges"])} edges. '
               'Diamond = selected player; node colour = K-means cluster. Accent edges connect the selected player; muted edges connect neighbours. Thicker edges mean higher similarity. Hover edge midpoints for scores; drag to rotate and scroll to zoom.')
    st.markdown('**Similarity ranking**')
    table=similar_ranking(ml,network)
    if table.empty:st.info('No players pass these filters. Lower Minimum similarity or change the search league.')
    else:st.dataframe(table.style.set_properties(**{'background-color':current_theme()['panel'],'color':current_theme()['fg']}),hide_index=True,column_config={'Similarity':st.column_config.NumberColumn(format='%.3f')})
    st.caption('Similarity is calculated from 17 standardised per-90 features, not from 3D distances. '
               'Positions use a weighted force-directed layout and have no physical units. '
               'Counts refer to player–club records with 900+ minutes. This compares playing profiles; it does not predict future performance.')
def _ld(ml, i):
    s = ml['load'].iloc[i].sort_values(ascending=False)
    return '+ ' + ', '.join(s.index[:2]) + '  |  − ' + ', '.join(s.index[-2:])

def cluster_fig(ml):
    fig = go.Figure()
    d = ml['d']
    for c in range(6):
        ix = np.where(ml['cl'] == c)[0]
        n = ml['cn'][c]
        fig.add_trace(go.Scatter(
            x=ml['pc'][ix, 0], y=ml['pc'][ix, 1], mode='markers', name=f'{n} ({len(ix)})',
            marker=dict(size=7, color=CCOL[list(SIG).index(n)], opacity=.75, line=dict(width=.8, color='#fff')),
            hovertext=[f'<b>{d.Player[i]}</b><br>{d.Squad[i]} · {POSN[d.Pos[i]]}<br>Cluster: {n}' for i in ix], hoverinfo='text'))
    fig.update_layout(xaxis=dict(title=f"PC1 (%{ml['var'][0] * 100:.0f})  {_ld(ml, 0)}"), yaxis=dict(title=f"PC2 (%{ml['var'][1] * 100:.0f})  {_ld(ml, 1)}"),
                      legend=dict(orientation='h', y=1.12))
    return style(fig, 640)

def cluster_table(ml):
    d, rows = ml['d'], []
    for c in range(6):
        q = d[ml['cl'] == c]
        top = ml['cent'].loc[c].sort_values(ascending=False).head(3)
        rows.append({'Cluster': ml['cn'][c], 'Records': len(q),
                     'Position mix': ' · '.join(f"{POSN[k]} %{(q.Pos == k).mean() * 100:.0f}" for k in ['DF', 'MF', 'FW']),
                     'Defining features (z)': ', '.join(f'{k} {v:+.1f}' for k, v in top.items()),
                     'Example players': ', '.join(q.sort_values('Min', ascending=False).Player.head(3))})
    return pd.DataFrame(rows)

def pg_clustering(p,gk):
    ml=fit_profiles(p)
    show(cluster_fig(ml))
    themed_table(cluster_table(ml))
    st.caption(f'{len(ml["d"]):,} outfield player–club records (900+ minutes), 17 standardised per-90 features. K-means: 6 clusters. PCA: 2D projection. Cluster names describe their average profiles; the algorithm did not use position labels. Distances in two dimensions approximate the full feature space.')

PAGES=[
    Page('clustering','Scatter Plot (PCA)','Scatter Plot (PCA)','K-means clustering · Playing-style clusters projected onto two principal components.',pg_clustering,10,'ML'),
    Page('similar','3D Network Diagram','3D Network Diagram','Player similarity · Cosine similarity connections, with an exact ranking table below.',pg_similar,11,'ML'),
]
if __name__=='__main__':launch(__file__,PAGES,part='ML')
