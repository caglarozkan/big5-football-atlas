"""Veri contract'i, chart aggregation'lari ve tum Streamlit sayfalarinin smoke checks'i."""
from pathlib import Path
import sys
import unittest
import subprocess
import tempfile
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from streamlit.testing.v1 import AppTest
import common,part1,part2,part3
import ml_charts as ML
from themes import THEMES
from unittest.mock import patch
import json

class DashboardChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p,cls.gk=common.load_data()

    def test_data_contract(self):
        self.assertEqual(len(self.p),2854)
        self.assertEqual(len(self.gk),212)
        self.assertEqual(self.p.Squad.nunique(),96)
        self.assertTrue(self.p.Player.is_unique)
        self.assertEqual(set(self.p.League),set(common.LG))
        self.assertTrue({'CrdY','CrdR','Nation_label','n90'}<=set(self.p))
        self.assertTrue((self.p.n90>0).all())

    def test_preprocessing_cli_from_other_directory(self):
        # Yeni ana dosya, farkli Working directory ile ayni dataset'i uretebilmeli.
        with tempfile.TemporaryDirectory() as output:
            result=subprocess.run([sys.executable,str(ROOT/'preprocess.py'),'--output-dir',output],
                                  cwd=output,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            for filename in ['players_clean.csv','goalkeepers_clean.csv']:
                pd.testing.assert_frame_equal(pd.read_csv(Path(output)/filename),pd.read_csv(ROOT/'data'/filename))
            self.assertTrue((Path(output)/'preprocessing_report.txt').exists())

    def test_part_ownership(self):
        expected=[{'treemap','map','quadrant'},{'sunburst','parallel','goalkeepers'},{'sankey','radar','diverging'}]
        for index,(module,ids) in enumerate(zip([part1,part2,part3],expected),1):
            self.assertEqual({p.id for p in module.PAGES},ids)
            self.assertTrue(all(p.part==index for p in module.PAGES))
        self.assertEqual(len(set.union(*expected)),9)
        self.assertEqual({p.id for p in ML.PAGES},{'clustering','similar'})
        self.assertTrue(all(p.part=='ML' for p in ML.PAGES))

    def test_sunburst_totals_and_layer_colours(self):
        for league in ['All',*common.LG]:
            trace=part2.sunburst(self.p,league).data[0]
            values=dict(zip(trace.ids,trace.values))
            for node,parent,color in zip(trace.ids,trace.parents,trace.marker.colors):
                depth=node.count('/')
                self.assertEqual(color,list(part2.SUN_COLORS.values())[depth])
                children=[values[k] for k,p in zip(trace.ids,trace.parents) if p==node]
                if children:self.assertEqual(values[node],sum(children))
            eligible=self.p[self.p.Age_group!='Unknown']
            if league!='All':eligible=eligible[eligible.League==league]
            self.assertEqual(sum(v for v,p in zip(trace.values,trace.parents) if p==''),len(eligible))

    def test_treemap_manual_minimum_and_totals(self):
        for league in ['All',*common.LG]:
            for minimum in [0,3,8,20]:
                trace,n=part1.treemap(self.p,league,'Goals',minimum)
                eligible=self.p[(self.p.Gls>=minimum)&(self.p.Gls>0)]
                if league!='All':eligible=eligible[eligible.League==league]
                self.assertEqual(n,len(eligible))
                self.assertEqual(trace.data[0].values[0],int(eligible.Gls.sum()))
        self.assertGreater(part1.treemap(self.p)[1],part1.treemap(self.p,min_goals=8)[1])
        trace,n=part1.treemap(self.p,size='Goals + assists')
        self.assertEqual(n,int(((self.p.Gls+self.p.Ast)>0).sum()))
        self.assertEqual(trace.data[0].values[0],int((self.p.Gls+self.p.Ast).sum()))
        self.assertEqual(part1.treemap(self.p,min_goals=999)[1],0)
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        self.assertEqual(at.number_input(key='tree_min_goals').value,0)
        at.selectbox(key='tree_lg').set_value('Ligue 1').run()
        at.number_input(key='tree_min_goals').set_value(int(self.p.Gls.max())).run()
        self.assertEqual(len(at.exception),0)
        self.assertTrue(at.info)

    def test_map_continuous_actual_counts(self):
        expected=self.p[self.p.Nation_iso.notna()].groupby('Nation_iso').size().to_dict()
        self.assertEqual(expected['ESP'],max(expected.values()))
        # Check every interpolated colour, not just the palette endpoints.
        rgb=np.array([common.rgb(c) for c in part1.MAP_COLORS],dtype=float)/255
        samples=np.vstack([a+(b-a)*np.linspace(0,1,256)[:,None] for a,b in zip(rgb,rgb[1:])])
        linear=np.where(samples<=.04045,samples/12.92,((samples+.055)/1.055)**2.4)
        luminance=linear@np.array([.2126,.7152,.0722])
        self.assertTrue((np.diff(luminance)<=1e-10).all(),'Higher counts must never become lighter')
        for t in THEMES.values():
            with patch('part1.current_theme',return_value=t),patch('common.current_theme',return_value=t):
                figure=part1.worldmap(self.p)
            trace=figure.data[0]
            self.assertEqual(dict(zip(trace.locations,trace.z)),expected)
            self.assertEqual(trace.zmin,0)
            self.assertEqual(trace.zmax,expected['ESP'])
            self.assertIsNone(trace.colorbar.ticktext)
            self.assertEqual(trace.colorscale[0][1],'#fde68a')
            self.assertEqual(trace.colorscale[-1][1],'#5b21b6')
            self.assertEqual(len(trace.colorscale),8)
            self.assertNotEqual(trace.colorscale[-1][1],figure.layout.geo.landcolor)
            self.assertNotEqual(trace.marker.line.color,'#ffffff')
            self.assertNotEqual(figure.layout.geo.landcolor,t['grid'])

    def test_map_single_palette_and_region(self):
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45)
        at.query_params['chart']='map'
        at.query_params['theme']='midnight'
        at.run()
        self.assertFalse(any(widget.label=='Colour palette' for widget in at.selectbox))
        at.radio(key='map_region').set_value('Europe').run()
        for theme in ['midnight','stadium']:
            at.selectbox(key='atlas_theme').set_value(theme).run()
            self.assertEqual(len(at.exception),0)
            spec=json.loads(at.get('plotly_chart')[0].proto.spec)
            self.assertEqual(spec['data'][0]['colorscale'][-1],[1.0,'#5b21b6'])
            self.assertEqual(spec['layout']['geo']['lonaxis']['range'],[-25,45])
            self.assertFalse(any(widget.label=='Colour palette' for widget in at.selectbox))

    def test_sankey_conservation_and_path_metadata(self):
        for last in ['Age group','Position']:
            trace=part3.sankey(self.p,last).data[0]
            incoming=np.zeros(len(trace.node.label));outgoing=incoming.copy()
            for a,b,v,row in zip(trace.link.source,trace.link.target,trace.link.value,trace.link.customdata):
                incoming[b]+=v;outgoing[a]+=v
                self.assertEqual(v,row[3])
                self.assertIn(row[1],common.LG)
            n=13
            np.testing.assert_array_equal(incoming[n:n+5],outgoing[n:n+5])
            for a,b in zip(trace.link.customdata[::2],trace.link.customdata[1::2]):self.assertEqual(a,b)

    def test_similar_excludes_query_and_obeys_league(self):
        ml=ML.fit_profiles(self.p)
        for league in common.LG:
            i,ix,s=ML.similar(ml,'Cole Palmer',10,league)
            self.assertNotIn(i,ix)
            self.assertTrue((ml['d'].iloc[ix].League==league).all())
            self.assertTrue(np.isfinite(s).all())
            self.assertTrue((np.diff(s)<=0).all())

    def test_network_pairwise_scores_and_filters(self):
        # Bilinen vektorler: q->a=.8, q->b=.6; a->b=.96.
        ml={'d':pd.DataFrame({'Player':['q','a','b','opposite','other'],
                             'League':['All league']*5}),
            'Z':np.array([[1.,0,0],[.8,.6,0],[.6,.8,0],[-1.,0,0],[0.,0,1]])}
        net=ML.similar_network_data(ml,'q',10,threshold=.5)
        self.assertEqual(net['ids'],[0,1,2])
        edges={(a,b):score for a,b,score,_ in net['edges']}
        self.assertAlmostEqual(edges[0,1],.8)
        self.assertAlmostEqual(edges[0,2],.6)
        self.assertAlmostEqual(edges[1,2],.96)
        np.testing.assert_allclose(net['positions'][0],np.zeros(3))
        star=ML.similar_network_data(ml,'q',10,threshold=.5,neighbour_links=False)
        self.assertEqual(len(star['edges']),2)
        empty=ML.similar_network_data(ml,'q',10,threshold=.9)
        self.assertEqual(empty['ids'],[0]);self.assertEqual(empty['edges'],[])
        self.assertIsNone(ML.similar_network_data(ml,'missing'))

    def test_network_figure_and_ranking(self):
        ml=ML.fit_profiles(self.p)
        net=ML.similar_network_data(ml,'Cole Palmer',15,'La Liga',.5)
        self.assertLessEqual(len(net['ids']),16)
        self.assertTrue((ml['d'].iloc[net['ids'][1:]].League=='La Liga').all())
        for a,b,score,_ in net['edges']:
            z=ml['Z'];expected=float(z[a]@z[b]/(np.linalg.norm(z[a])*np.linalg.norm(z[b])))
            self.assertAlmostEqual(score,expected)
            self.assertGreaterEqual(score,.5)
        again=ML.similar_network_data(ml,'Cole Palmer',15,'La Liga',.5)
        for i in net['ids']:np.testing.assert_allclose(net['positions'][i],again['positions'][i])
        fig=ML.similar_network_fig(ml,net)
        fig.to_json()
        self.assertTrue(all(trace.type=='scatter3d' for trace in fig.data))
        self.assertEqual(sum(len(t.customdata) for t in fig.data if t.meta['kind']=='nodes'),len(net['ids']))
        ranking=ML.similar_ranking(ml,net)
        self.assertEqual(len(ranking),len(net['ids'])-1)
        self.assertTrue(ranking.Similarity.is_monotonic_decreasing)
        self.assertNotIn('Cole Palmer',set(ranking.Player))

    def test_empty_filters_and_parallel_data(self):
        self.assertEqual(len(part2.parallel_data(self.p)),1450)
        empty=self.p.iloc[:0]
        self.assertEqual(part1.quadrant(empty)[1],0)
        self.assertEqual(part2.gk_scatter(self.gk.iloc[:0])[1],0)
        self.assertEqual(len(part2.parallel_data(empty)),0)

    def test_all_dashboard_pages(self):
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        self.assertEqual(len(at.exception),0)
        pages=part1.PAGES+part2.PAGES+part3.PAGES+ML.PAGES
        self.assertEqual(at.radio(key='atlas_page_all').options,[page.label for page in pages])
        self.assertFalse(any(r.label=='Section' for r in at.radio))
        for page in pages:
            with self.subTest(page=page.id):
                at.radio(key='atlas_page_all').set_value(page.id).run()
                self.assertEqual(len(at.exception),0,[e.message for e in at.exception])
                self.assertEqual(at.subheader[0].value,page.title)
        at.radio(key='atlas_page_all').set_value('radar').run()
        at.radio(key='radar_mode').set_value('Pick manually').run()
        picker=at.selectbox(key='radar_DF_0_player')
        picker.set_value(picker.options[1]).run()
        self.assertEqual(len(at.exception),0)
        at.radio(key='atlas_page_all').set_value('similar').run()
        at.selectbox(key='similar_lg').set_value('La Liga').run()
        at.slider(key='similar_threshold').set_value(.5).run()
        self.assertEqual(len(at.exception),0)
        table=at.dataframe[0].value
        self.assertTrue((table.League=='La Liga').all())
        self.assertTrue((table.Similarity>=.5).all())
        at.checkbox(key='similar_neighbours').uncheck().run()
        at.slider(key='similar_threshold').set_value(1.).run()
        self.assertEqual(len(at.exception),0)
        at.radio(key='atlas_page_all').set_value('sunburst').run()
        at.selectbox(key='sun_lg').set_value('La Liga').run()
        at.button[0].click().run()
        self.assertEqual(at.selectbox(key='sun_lg').value,'All')
        self.assertEqual(len(at.exception),0)

    def test_standalone_parts(self):
        for index in [1,2,3]:
            at=AppTest.from_file(str(ROOT/f'part{index}.py'),default_timeout=45).run()
            self.assertEqual(len(at.exception),0,[e.message for e in at.exception])
            self.assertEqual(len(at.radio(key=f'atlas_page_{index}').options),3)

    def test_standalone_ml(self):
        at=AppTest.from_file(str(ROOT/'ml_charts.py'),default_timeout=45).run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(len(at.radio(key='atlas_page_ML').options),2)

    def test_theme_preserves_selection_and_semantic_colours(self):
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        at.radio(key='atlas_page_all').set_value('sunburst').run()
        at.selectbox(key='sun_lg').set_value('La Liga').run()
        for name,t in THEMES.items():
            at.selectbox(key='atlas_theme').set_value(name).run()
            self.assertEqual(len(at.exception),0,[e.message for e in at.exception])
            self.assertEqual(at.radio(key='atlas_page_all').value,'sunburst')
            self.assertEqual(at.selectbox(key='sun_lg').value,'La Liga')
            spec=json.loads(at.get('plotly_chart')[0].proto.spec)
            self.assertEqual(spec['layout']['paper_bgcolor'],t['panel'])
            self.assertEqual(set(spec['data'][0]['marker']['colors']),set(part2.SUN_COLORS.values()))

    def test_theme_reaches_canvas_sankey_and_ml(self):
        rows=part2.parallel_data(self.p)[:3]
        ml=ML.fit_profiles(self.p)
        net=ML.similar_network_data(ml,'Cole Palmer')
        for t in THEMES.values():
            with patch('themes.current_theme',return_value=t):
                self.assertIn(t['fg'],part2.parallel_html(rows))
            with patch('common.current_theme',return_value=t),patch('part3.current_theme',return_value=t),patch('ml_charts.current_theme',return_value=t):
                html=part3.sankey_html(part3.sankey(self.p))
                self.assertIn(t['panel_alt'],html)
                fig=ML.similar_network_fig(ml,net)
                self.assertEqual(fig.layout.scene.bgcolor,t['panel'])
                self.assertEqual(fig.layout.font.color,t['fg'])

    def test_shared_url_restores_ml_and_theme(self):
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45)
        at.query_params['chart']='similar'
        at.query_params['theme']='midnight'
        at.run()
        self.assertEqual(len(at.exception),0)
        self.assertEqual(at.radio(key='atlas_page_all').value,'similar')
        self.assertEqual(at.selectbox(key='atlas_theme').value,'midnight')

    def test_chart_type_names(self):
        pages=part1.PAGES+part2.PAGES+part3.PAGES+ML.PAGES
        self.assertNotIn('Goalkeepers',[p.label for p in pages])
        self.assertNotIn('World map',[p.label for p in pages])
        self.assertEqual(next(p.label for p in pages if p.id=='goalkeepers'),'Scatter Plot')
        self.assertEqual(next(p.label for p in pages if p.id=='map'),'Choropleth Map')

if __name__=='__main__':
    unittest.main(verbosity=2)
