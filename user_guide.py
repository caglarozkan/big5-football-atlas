"""User-facing guidance for the existing dashboard charts."""
import streamlit as st

CHART_GUIDES = {'treemap': ('Hover over a tile for details. Click a league or club to drill down; use the path '
             'bar to return. Change Size to compare goals or goals plus assists.',
             'Larger tiles represent more attacking output. Colour represents goals minus expected '
             'goals (xG), not total goals.'),
 'map': ('Choose a region and hover over a country to see its player count and league breakdown.',
         'Darker colours indicate more player–club records by nationality, not the location of '
         'their clubs.'),
 'quadrant': ('Choose a position, league and playing-time threshold. Hover over a point to inspect '
              'a player.',
              'Higher means more successful take-ons per 90; further right means more turnovers. '
              'Dashed lines are group medians, not performance targets.'),
 'sunburst': ('Click a slice to explore its children. Click the centre or All leagues / Reset to '
              'return.',
              'The rings represent league, position and age group from inside to outside. Larger '
              'slices represent more records.'),
 'parallel': ('Hover over a line to highlight it. Drag along an axis to filter a range; click the '
              'axis to clear it. Use Club → Player slots to highlight up to five players.',
              'Each line is a player–club record. Each axis is a different metric. Switch to Per '
              '90 minutes to reduce the effect of playing time.'),
 'goalkeepers': ('Filter by league and minimum matches. Change Colour and hover over points to '
                 'inspect goalkeepers.',
                 'The axes show matches and goals conceded; marker size represents saves. The '
                 'trend line is descriptive, not a measure of individual quality.'),
 'sankey': ('Hover over visible links for details. Click a nationality or league block to focus '
            'its connections; click again or use Reset to clear.',
            'Wider bands represent more player–club records. Flows connect nationality, league and '
            'age group or position; they do not represent transfers.'),
 'radar': ('Choose a position and select players manually or use the automatic Top 3 option. Hover '
           'over the chart and consult the comparison table.',
           'Percentiles compare players with peers in the same league and position. The automatic '
           'selection is based on the chosen metrics, not overall ability.'),
 'diverging': ('Select a metric, position, league and minimum minutes. Hover over bars to inspect '
               'the values.',
               'Positive differences indicate output above expectation; negative differences '
               'indicate output below expectation. These are historical differences, not '
               'predictions.'),
 'clustering': ('Hover over points to identify players. Click legend entries to toggle clusters; '
                'double-click an entry to isolate it. Consult the cluster table for examples.',
                'Colours identify six K-means clusters. PCA compresses 17 standardized features '
                'into two dimensions; nearby points are only an approximation of similarity.'),
 'similar': ('Choose a club and player, adjust the similarity threshold, drag to rotate and scroll '
             'to zoom. Hover over edge midpoints for scores; use Reset 3D view to restore the '
             'camera.',
             'The diamond is the selected player. Node colours indicate clusters and thicker edges '
             'indicate higher similarity. Use the ranking table for exact scores; 3D distances are '
             'not similarity scores.')}

GLOSSARY = {
    'xG (Expected Goals)': 'The expected number of goals based on the quality of shots.',
    'xAG (Expected Assisted Goals)': 'Expected goals from shots created by a player’s passes.',
    'npxG (Non-Penalty Expected Goals)': 'Expected goals excluding penalty kicks.',
    'Per 90': 'A statistic normalized to 90 minutes of playing time.',
    'Key Passes (KP)': 'Passes that directly lead to a shot.',
    'Progressive Passes (PrgP)': 'Passes that significantly advance the ball towards the opponent’s goal.',
    'Progressive Carries (PrgC)': 'Carries that significantly advance the ball towards the opponent’s goal.',
    'Take-ons': 'Attempts to dribble past an opponent.',
    'Successful Take-ons': 'Attempts in which a player successfully dribbles past an opponent.',
    'Turnovers': 'Possession losses through miscontrols and dispossessions in this dashboard.',
    'SCA (Shot-Creating Actions)': 'Offensive actions that directly contribute to a shot.',
    'Tackles (Tkl)': 'Challenges made to take the ball away from an opponent.',
    'Interceptions (Int)': 'Actions that intercept an opponent’s pass.',
    'Clearances (Clr)': 'Defensive actions that remove the ball from dangerous areas.',
    'Blocks': 'Defensive actions that block an opponent’s shot or pass.',
    'Aerial Duels Won': 'The number of aerial challenges won by a player.',
    'Save %': 'The percentage of shots on target saved by a goalkeeper.',
    'Clean Sheet (CS)': 'A match completed without conceding a goal.',
    'PSxG+/−': 'Post-shot expected goals minus goals conceded, adjusted to exclude own goals. Positive values generally indicate more goals prevented than expected.'
}

@st.dialog("Quick Start Guide")
def show_quick_guide():
    st.markdown("""
        ### Choose a visualization
        Select one of the 11 available charts.

        ### Customize your analysis
        Adjust the available filters to explore leagues,
        players and positions.

        ### Interact with charts
        Hover, click, zoom or select chart elements
        where supported.

        ### Interpret the results
        Read each chart's interaction and interpretation guide.

        ### Personalize your dashboard
        Use the theme selector to change the appearance.
    """)

    if st.button("Close", key="close_guide"):
        st.rerun()


@st.dialog("Football Statistics Glossary", width="large")
def show_glossary():
    search = st.text_input(
        "Search football statistics",
        placeholder="e.g. xG, passes, tackles..."
    )

    search = search.strip().lower()

    results = {
        term: definition
        for term, definition in GLOSSARY.items()
        if search in term.lower()
        or search in definition.lower()
    }

    with st.container(height=350, border=False):
        if results:
            for term, definition in results.items():
                st.markdown(f"**{term}**")
                st.caption(definition)
                st.divider()
        else:
            st.info("No matching statistics found.")

    if st.button("Close", key="close_glossary"):
        st.rerun()


def quick_start():
    space, guide, glossary = st.columns([6, 1.5, 1.5])

    with guide:
        if st.button(
            "Quick Guide",
            icon=":material/help:",
            use_container_width=True
        ):
            show_quick_guide()

    with glossary:
        if st.button(
            "Glossary",
            icon=":material/menu_book:",
            use_container_width=True
        ):
            show_glossary()

def chart_guide(chart_id):
    guide = CHART_GUIDES.get(chart_id)
    if guide:
        with st.container(border=True):
            st.markdown(f"**How to interact:** {guide[0]}")
            st.markdown(f"**How to interpret:** {guide[1]}")
