"""
CS 230 Final Project - Central Park Squirrel Census (2018)
Names: Jaynil Patel, Andrew Sorvillo, Avik Singh, Emilson Syliant
Data source: NYC Open Data, 2018 Central Park Squirrel Census
Description: A Streamlit app for Central Park tour guides that maps squirrel
sightings by fur color, compares behaviors between the AM and PM shifts, and
ranks the park hectares with the most sightings of a behavior.
LLM used: Claude (Anthropic)
"""

import pandas as pd
import streamlit as st

FILE = "export.csv"
BEHAVIORS = ["Running", "Chasing", "Climbing", "Eating", "Foraging"]


#[AI_REWRITE]
# Our rewrite of the AI's load_data. The AI version used rename(), dropna(),
# and string cleaning on the whole file. Ours only does what the app needs.
def load_data(filename):
    # step 1: read the CSV into a DataFrame
    df = pd.read_csv(filename)
    # step 2: the file stores longitude in X and latitude in Y,
    # but st.map needs columns named lat and lon, so we copy them
    df["lat"] = df["Y"]
    df["lon"] = df["X"]
    # step 3: return the DataFrame. Missing fur colors are NOT removed here,
    # because Q2 and Q3 still need those rows (see question1)
    return df


#[REUSE_FUNC]
# One function builds the AM/PM dropdown for all three questions.
# label has a default value, so most calls only need to pass a key.
def pick_shift(key, label="Survey shift:"):
    shift = st.selectbox(label, ["AM", "PM"], key=key)
    return shift


def filter_sightings(df, colors, shift):
    filtered = df[(df["Primary Fur Color"].isin(colors)) & (df["Shift"] == shift)]
    return filtered


def question1(df):
    st.header("Where were squirrels of certain fur colors seen?")

    # remove sightings with no fur color recorded (only matters for this question)
    df = df[df["Primary Fur Color"].notna()]

    color_options = ["Black", "Cinnamon", "Gray"]
    colors = st.multiselect("Fur color(s):", color_options, default=color_options)
    shift = pick_shift("q1_shift")

    results = filter_sightings(df, colors, shift)

    #[INPUT_CHECK]
    # if statements catch an empty selection or empty results before mapping
    if len(colors) == 0:
        st.warning("Pick at least one fur color.")
    elif len(results) == 0:
        st.warning("No sightings match those choices.")
    else:
        st.write("Sightings found:", len(results))
        st.map(results[["lat", "lon"]], zoom=13, size=5)


def question2(df):
    st.header("What percent of sightings showed each behavior?")

    shift = pick_shift("q2_shift")
    chosen = st.multiselect("Behavior(s):", BEHAVIORS, default=BEHAVIORS)

    if len(chosen) == 0:
        st.warning("Pick at least one behavior.")
    else:
        shift_df = df[df["Shift"] == shift]
        total = len(shift_df)

        # one squirrel can do several things, so each behavior is divided by
        # ALL sightings in the shift. The percents will not add up to 100.
        percents = []
        for behavior in chosen:
            count = len(shift_df[shift_df[behavior] == True])
            percents.append(round(count / total * 100, 1))

        chart_df = pd.DataFrame({"Behavior": chosen, "Percent": percents})
        st.write("Total sightings in the", shift, "shift:", total)
        st.bar_chart(chart_df, x="Behavior", y="Percent", horizontal=True)
        st.write("A squirrel can do more than one thing, so the bars do not add up to 100%.")


def question3(df):
    st.header("Which areas of the park had the most sightings of a behavior?")

    behavior = st.selectbox("Behavior:", BEHAVIORS, key="q3_behavior")
    shift = pick_shift("q3_shift")
    top_n = st.slider("Number of areas to show:", 1, 20, 5)

    matches = df[(df["Shift"] == shift) & (df[behavior] == True)]

    if len(matches) == 0:
        st.warning("No sightings match those choices.")
    else:
        #[LOOP_VS_PANDAS]
        # Way 1: count sightings in each hectare with a loop and a dictionary
        counts = {}
        for hectare in matches["Hectare"].tolist():
            if hectare in counts:
                counts[hectare] += 1
            else:
                counts[hectare] = 1

        # Way 2: let pandas count them with value_counts()
        pandas_counts = matches["Hectare"].value_counts()

        # check that every hectare has the same count both ways
        same = True
        for hectare in counts:
            if counts[hectare] != pandas_counts[hectare]:
                same = False

        table = pd.DataFrame({"Hectare": list(counts.keys()), "Sightings": list(counts.values())})
        table = table.sort_values("Sightings", ascending=False)
        table = table.head(top_n)

        st.write("Top", top_n, "hectares for", behavior, "during the", shift, "shift:")
        st.dataframe(table, hide_index=True)
        st.caption("Loop count matches pandas count: " + str(same))

        #[MANUAL_CALC]
        # find the busiest hectare with our own loop, then compare to .max()
        busiest = ""
        most = 0
        for hectare in counts:
            if counts[hectare] > most:
                most = counts[hectare]
                busiest = hectare
        st.write("Busiest hectare:", busiest, "with", most, "sightings")
        st.caption("Our loop max: " + str(most) + " | pandas .max(): " + str(table["Sightings"].max()))


#[DICT_DRIVEN]
# The sidebar choices come from this dictionary. Each label points to the
# function that draws that page, so adding a page only means adding one line.
PAGES = {
    "Q1: Fur color map": question1,
    "Q2: Behaviors by shift": question2,
    "Q3: Top hectares": question3,
}


def main():
    st.title("Central Park Squirrel Sightings (2018)")

    #[INPUT_CHECK]
    # try/except: if the CSV is missing or can't be read, show a clear message
    # instead of crashing the whole app
    try:
        df = load_data(FILE)
    except:
        st.error("Could not load " + FILE + ". Make sure it is in the same folder as app.py.")
        st.stop()

    page = st.sidebar.radio("Pick a question:", list(PAGES.keys()))
    PAGES[page](df)


main()